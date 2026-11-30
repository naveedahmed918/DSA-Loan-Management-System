# Copyright (c) 2026
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, getdate

from dsa_loan.dsa_loan_portal.doctype.loan_application.loan_application import FRANCHISE_SHARE
from dsa_loan.dsa_loan_portal.utils import check_range

RECEIVED = ("Paid", "Partially Paid")
FROZEN = ("Partially Paid", "Paid")  # money already went out: the deducted clawbacks are kept as they were
CLAWBACK_SKIP = ("Waived", "Disputed")


class FranchiseSettlement(Document):
	"""Pays a franchise its share of the commission actually received for its loans in a period.
	The share is booked earlier as a Purchase Invoice per loan (franchise_invoicing.py); the Commissions Settled table
	shows each commission paid here with that Purchase Invoice."""

	def validate(self):
		check_range(self, "settlement_period_from", "settlement_period_to")
		if frappe.db.exists(
			"Franchise Settlement", {"settlement_number": self.settlement_number, "name": ("!=", self.name)}
		):
			frappe.throw(_("Settlement number {0} is already used.").format(self.settlement_number))
		self.validate_no_overlap()
		# The franchise's share depends on each loan's Business Channel: 30% Franchise Operated, 60% Franchise Owned.
		calcs = frappe.get_all(
			"Commission Calculation",
			filters={
				"franchise": self.franchise,
				"calculation_status": ("in", RECEIVED),
				"calculation_date": ("between", [self.settlement_period_from, self.settlement_period_to]),
			},
			fields=["name", "gross_commission", "loan_application"],
			order_by="calculation_date asc",
		)
		total = share = 0
		self.set("commissions", [])
		for c in calcs:
			channel, invoice = frappe.db.get_value("Loan Application", c.loan_application, ["business_channel", "purchase_invoice"])
			pct = FRANCHISE_SHARE.get(channel, 0)
			total += flt(c.gross_commission)
			share += flt(c.gross_commission) * pct / 100
			status = frappe.db.get_value("Purchase Invoice", invoice, "status") if invoice else None
			self.append("commissions", {
				"commission_calculation": c.name, "loan_application": c.loan_application, "business_channel": channel,
				"gross_commission": c.gross_commission, "share_percentage": pct,
				"share_amount": flt(flt(c.gross_commission) * pct / 100, 2), "purchase_invoice": invoice,
				"purchase_invoice_status": status or _("Not created")})
		self.total_gross_commission = flt(total, 2)
		self.franchise_share_amount = flt(share, 2)
		self.set_clawbacks()
		self.franchise_share_percentage = flt(share / total * 100, 2) if total else 0
		self.net_payable = flt(
			self.franchise_share_amount - flt(self.clawback_deduction) - flt(self.deductions) + flt(self.gst_amount)
			- flt(self.tds_amount), 2
		)
		if self.has_value_changed("settlement_status") and self.settlement_status == "Paid" and not self.settlement_date:
			frappe.throw(_("Enter the Settlement Date before marking it Paid."))

	def set_clawbacks(self):
		"""The franchise gives back its share (30% / 60% by channel) of every clawback on its loans, once: each clawback
		is taken off the first settlement saved after it (dated up to the period end) and stays with that settlement.
		Waived and Disputed clawbacks are left out until they are settled. A paid settlement keeps what it deducted;
		a cancelled one gives its clawbacks back to the next settlement."""
		before = self.get_doc_before_save()
		frozen = self.settlement_status in FROZEN and before and before.settlement_status in FROZEN
		if self.settlement_status == "Cancelled":
			self.set("clawbacks", [])
		elif not frozen:
			rows = frappe.db.sql(
				"""select cb.name, cb.loan_application, cb.clawback_reason, cb.recovery_status, cb.clawback_amount,
					la.business_channel
				from `tabCommission Clawback` cb join `tabLoan Application` la on la.name = cb.loan_application
				where la.franchise = %(franchise)s and cb.clawback_date <= %(end)s and cb.recovery_status not in %(skip)s
					and (ifnull(cb.franchise_settlement, '') = '' or cb.franchise_settlement = %(me)s)
				order by cb.clawback_date, cb.creation""",
				{"franchise": self.franchise, "end": self.settlement_period_to, "skip": CLAWBACK_SKIP, "me": self.name or ""},
				as_dict=True,
			)
			self.set("clawbacks", [])
			for r in rows:
				pct = FRANCHISE_SHARE.get(r.business_channel, 0)
				if not pct:
					continue
				self.append("clawbacks", {
					"commission_clawback": r.name, "loan_application": r.loan_application, "clawback_reason": r.clawback_reason,
					"recovery_status": r.recovery_status, "clawback_amount": r.clawback_amount, "share_percentage": pct,
					"share_amount": flt(flt(r.clawback_amount) * pct / 100, 2)})
		self.clawback_deduction = flt(sum(flt(r.share_amount) for r in self.clawbacks), 2)

	def on_update(self):
		"""Mark the deducted clawbacks as taken by this settlement; release any it no longer deducts."""
		mine = [r.commission_clawback for r in self.clawbacks]
		for name in frappe.get_all("Commission Clawback", {"franchise_settlement": self.name}, pluck="name"):
			if name not in mine:
				frappe.db.set_value("Commission Clawback", name, "franchise_settlement", None, update_modified=False)
		for name in mine:
			frappe.db.set_value("Commission Clawback", name, "franchise_settlement", self.name, update_modified=False)

	def on_trash(self):
		for name in frappe.get_all("Commission Clawback", {"franchise_settlement": self.name}, pluck="name"):
			frappe.db.set_value("Commission Clawback", name, "franchise_settlement", None, update_modified=False)

	def validate_no_overlap(self):
		"""A franchise's commission for a period may only be settled once."""
		if self.settlement_status == "Cancelled":
			return
		others = frappe.get_all(
			"Franchise Settlement",
			filters={"franchise": self.franchise, "settlement_status": ("!=", "Cancelled"), "name": ("!=", self.name)},
			fields=["name", "settlement_period_from", "settlement_period_to"],
		)
		start, end = getdate(self.settlement_period_from), getdate(self.settlement_period_to)
		for o in others:
			if getdate(o.settlement_period_from) <= end and start <= getdate(o.settlement_period_to):
				frappe.throw(_("Settlement {0} already covers part of this period for {1}.").format(o.name, self.franchise))
