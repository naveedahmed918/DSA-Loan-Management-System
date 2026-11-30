"""Franchise Purchase Invoice: the franchise's share of the commission, booked as soon as the lender is billed.

When the lender's Sales Invoice is raised for a franchise loan (invoicing.process -> automation.on_sales_invoice_raised):

  Business Channel     Purchase Invoice on the franchise (its ERPNext Supplier)
  DSA Owned            none - the DSA keeps the whole commission
  Franchise Operated   30% of each commission line on the Sales Invoice
  Franchise Owned      60% of each commission line on the Sales Invoice

The Purchase Invoice is left as a Draft for DSA Accounts to check and submit. It carries:
  - GST 18% only when the franchise has a GSTIN (CGST + SGST in the same state, IGST across states);
  - TDS under section 194H (commission), 2%, through ERPNext's Tax Withholding Category, so the yearly threshold
    (Rs 20,000 per franchise) is applied by ERPNext.
The franchise is paid through its Franchise Settlement, only once the lender's payout is reconciled; the settlement
lists each commission with its Purchase Invoice.

A clawback on a franchise loan recovers the franchise's share too: the draft Purchase Invoice line is reduced, or,
once the invoice is submitted, a Debit Note (Purchase Invoice return, Draft) is made against it; the same share is
taken off the franchise's next Franchise Settlement. Disputed and Waived clawbacks wait until they leave that status.
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_years, flt, getdate, nowdate

from dsa_loan.dsa_loan_portal.doctype.loan_application.loan_application import FRANCHISE_SHARE

ITEM_CODE = "Franchise Commission Share"
TDS_CATEGORY = "194H - Commission or Brokerage"
TDS_RATE = 2  # section 194H, from 1 Oct 2024
TDS_THRESHOLD = 20000  # per franchise per financial year, from 1 Apr 2025
TDS_FIRST_FY = "2025-04-01"
TDS_YEARS = 6
PAYMENT_DAYS = 30
CHANNELS = ("Franchise Operated", "Franchise Owned")
CLAWBACK_SKIP = ("Waived", "Disputed")  # not agreed / not charged: the franchise keeps its share for now
IN_STATE, INTER_STATE = "Input GST In-state 18%", "Input GST Inter-state 18%"


def share_percent(channel):
	return flt(FRANCHISE_SHARE.get(channel, 0))


# ---------------------------------------------------------------- setup (after every migrate)

def _account(company, abbr, name, parent, rate):
	full = f"{name} - {abbr}"
	if not frappe.db.exists("Account", full):
		frappe.get_doc({"doctype": "Account", "account_name": name, "company": company, "parent_account": parent,
		                "account_type": "Tax", "tax_rate": rate, "is_group": 0}).insert(ignore_permissions=True)
	return full


def _purchase_template(company, abbr, title, rows):
	name = f"{title} - {abbr}"
	if not frappe.db.exists("Purchase Taxes and Charges Template", name):
		frappe.get_doc({"doctype": "Purchase Taxes and Charges Template", "title": title, "company": company,
		                "taxes": [{"category": "Total", "add_deduct_tax": "Add", "charge_type": "On Net Total",
		                           "account_head": acc, "rate": rate, "description": desc} for acc, rate, desc in rows]
		                }).insert(ignore_permissions=True)
	return name


def expense_account(company):
	abbr = frappe.db.get_value("Company", company, "abbr")
	return (frappe.db.exists("Account", f"Commission on Sales - {abbr}")
	        or frappe.db.get_value("Company", company, "default_expense_account"))


def ensure_setup():
	"""Purchase item, input GST accounts and templates, TDS Payable and the 194H withholding category."""
	if not frappe.db.exists("DocType", "Purchase Invoice"):
		return  # ERPNext not installed
	tds_accounts = []
	for company, abbr in frappe.get_all("Company", fields=["name", "abbr"], as_list=True):
		parent = frappe.db.get_value("Account", {"company": company, "account_name": "Duties and Taxes", "is_group": 1})
		if not parent:
			continue
		cgst = _account(company, abbr, "Input Tax CGST", parent, 9)
		sgst = _account(company, abbr, "Input Tax SGST", parent, 9)
		igst = _account(company, abbr, "Input Tax IGST", parent, 18)
		tds_accounts.append({"company": company, "account": _account(company, abbr, "TDS Payable", parent, TDS_RATE)})
		_purchase_template(company, abbr, IN_STATE, [(cgst, 9, "CGST @ 9%"), (sgst, 9, "SGST @ 9%")])
		_purchase_template(company, abbr, INTER_STATE, [(igst, 18, "IGST @ 18%")])

	if not frappe.db.exists("Item", ITEM_CODE):
		group = "Services" if frappe.db.exists("Item Group", "Services") else frappe.db.get_value("Item Group", {"is_group": 0})
		frappe.get_doc({
			"doctype": "Item", "item_code": ITEM_CODE, "item_name": ITEM_CODE, "item_group": group, "stock_uom": "Nos",
			"is_stock_item": 0, "is_sales_item": 0, "is_purchase_item": 1,
			"description": "Franchise's share of the DSA commission on a disbursed loan",
			"item_defaults": [{"company": c, "expense_account": expense_account(c)} for c in frappe.get_all("Company", pluck="name")],
		}).insert(ignore_permissions=True)

	if tds_accounts and not frappe.db.exists("Tax Withholding Category", TDS_CATEGORY):
		start = getdate(TDS_FIRST_FY)
		frappe.get_doc({
			"doctype": "Tax Withholding Category", "name": TDS_CATEGORY, "category_name": TDS_CATEGORY,
			# 194H has only the yearly limit; with the per-invoice limit left on, ERPNext reads 0 as "always deduct"
			"disable_transaction_threshold": 1,
			"rates": [{"from_date": add_years(start, i), "to_date": add_days(add_years(start, i + 1), -1),
			           "tax_withholding_rate": TDS_RATE, "cumulative_threshold": TDS_THRESHOLD} for i in range(TDS_YEARS)],
			"accounts": tds_accounts,
		}).insert(ignore_permissions=True)
	elif frappe.db.exists("Tax Withholding Category", TDS_CATEGORY) and not frappe.db.get_value(
			"Tax Withholding Category", TDS_CATEGORY, "disable_transaction_threshold"):
		frappe.db.set_value("Tax Withholding Category", TDS_CATEGORY, "disable_transaction_threshold", 1)


# ---------------------------------------------------------------- the franchise as a supplier

def franchise_supplier(franchise_name):
	f = frappe.get_doc("Franchise", franchise_name)
	supplier = f.erpnext_supplier if f.erpnext_supplier and frappe.db.exists("Supplier", f.erpnext_supplier) else None
	supplier = supplier or frappe.db.get_value("Supplier", {"supplier_name": f.franchise_name})
	if not supplier:
		group = "Services" if frappe.db.exists("Supplier Group", "Services") else frappe.db.get_value("Supplier Group", {"is_group": 0})
		supplier = frappe.get_doc({
			"doctype": "Supplier", "supplier_name": f.franchise_name, "supplier_group": group, "supplier_type": "Company",
			"country": "India", "tax_id": f.gstin, "tax_withholding_category": TDS_CATEGORY,
		}).insert(ignore_permissions=True).name
	else:
		values = {"tax_withholding_category": TDS_CATEGORY}
		if f.gstin:
			values["tax_id"] = f.gstin
		frappe.db.set_value("Supplier", supplier, values)
	if f.erpnext_supplier != supplier:
		frappe.db.set_value("Franchise", f.name, "erpnext_supplier", supplier)
	return supplier


def gst_template(company, franchise_name):
	"""None without the franchise's GSTIN; IGST when its state code differs from the company's GSTIN."""
	gstin = (frappe.db.get_value("Franchise", franchise_name, "gstin") or "").strip()
	if not gstin:
		return None
	company_gstin = (frappe.db.get_value("Company", company, "tax_id") or "").strip()
	abbr = frappe.db.get_value("Company", company, "abbr")
	title = INTER_STATE if company_gstin and company_gstin[:2] != gstin[:2] else IN_STATE
	name = f"{title} - {abbr}"
	return name if frappe.db.exists("Purchase Taxes and Charges Template", name) else None


def _apply_taxes(pi, template):
	from erpnext.controllers.accounts_controller import get_taxes_and_charges

	pi.taxes_and_charges = template
	pi.set("taxes", [])
	for row in get_taxes_and_charges("Purchase Taxes and Charges Template", template):
		pi.append("taxes", row)


# ---------------------------------------------------------------- Purchase Invoice after the Sales Invoice

def create_purchase_invoice(app, invoice, lines):
	"""automation.on_sales_invoice_raised: the franchise's share of each commission line on `invoice`."""
	if app.business_channel not in CHANNELS or not app.franchise:
		return None
	pct = share_percent(app.business_channel)
	if not pct:
		return None
	existing = frappe.db.get_value("Loan Application", app.name, "purchase_invoice")
	replaced = None
	if existing and frappe.db.exists("Purchase Invoice", existing):
		status = frappe.db.get_value("Purchase Invoice", existing, "docstatus")
		if status == 1:
			frappe.msgprint(_("Franchise Purchase Invoice {0} is already submitted; adjust it by hand if the commission "
			                  "changed.").format(existing), indicator="orange", alert=True)
			return None
		if status == 0:  # the Sales Invoice was raised again: draw the draft again from the new one
			frappe.delete_doc("Purchase Invoice", existing, force=True, ignore_permissions=True)
			replaced = existing

	customer_name = frappe.db.get_value("Loan Customer", app.loan_customer, "customer_name")
	expense = expense_account(invoice.company)
	pi = frappe.new_doc("Purchase Invoice")
	pi.update({
		"company": invoice.company,
		"supplier": franchise_supplier(app.franchise),
		"posting_date": nowdate(),
		"bill_date": nowdate(),
		"due_date": add_days(nowdate(), PAYMENT_DAYS),
		"apply_tds": 1,
		"tax_withholding_category": TDS_CATEGORY,
		"remarks": _("Franchise share ({0}, {1}%) of the DSA commission on Loan Application {2} ({3}); lender Sales Invoice {4}. "
		             "Pay through the Franchise Settlement once the lender's payout is reconciled.").format(
			app.business_channel, flt(pct), app.name, customer_name, invoice.name),
	})
	for d in lines:
		pi.append("items", {
			"item_code": ITEM_CODE, "qty": 1, "rate": flt(flt(d.commission) * pct / 100, 2), "expense_account": expense,
			"description": _("{0}% of commission {1} ({2}) on disbursement {3} of {4} dated {5} - {6} ({7}) [{8}]").format(
				flt(pct), frappe.format(d.commission, "Currency"), app.business_channel, d.disbursement_number,
				frappe.format(d.current_disbursement_amount, "Currency"), frappe.format(d.disbursement_date, "Date"),
				customer_name, app.name, d.calculation),
		})
	pi.set_missing_values()
	template = gst_template(invoice.company, app.franchise)
	if template:
		_apply_taxes(pi, template)
	pi.flags.ignore_permissions = True
	pi.insert()  # Draft: DSA Accounts checks and submits it

	from dsa_loan.dsa_loan_portal.invoicing import _set

	_set(app, purchase_invoice=pi.name, purchase_invoice_amount=pi.grand_total)
	ci = frappe.db.get_value("Commission Invoice", {"erpnext_sales_invoice": invoice.name})
	if ci:
		frappe.db.set_value("Commission Invoice", ci, "erpnext_purchase_invoice", pi.name)
	if replaced and replaced != pi.name:  # point everything that named the old draft at the new one
		frappe.db.sql("update `tabFranchise Settlement Commission` set purchase_invoice = %s where purchase_invoice = %s",
		              (pi.name, replaced))
		frappe.db.sql("update `tabCommission Invoice` set erpnext_purchase_invoice = %s where erpnext_purchase_invoice = %s",
		              (pi.name, replaced))
		frappe.db.sql("update `tabCommission Clawback` set erpnext_purchase_invoice = null where erpnext_purchase_invoice = %s",
		              (replaced,))
	# a redrafted invoice keeps the clawbacks already taken off the old draft
	for cb in frappe.get_all("Commission Clawback", {"loan_application": app.name}, ["name", "recovery_status"], order_by="creation"):
		if cb.recovery_status in CLAWBACK_SKIP:
			frappe.db.set_value("Commission Clawback", cb.name, "erpnext_purchase_invoice", None, update_modified=False)
		else:
			recover_on_clawback(frappe.get_doc("Commission Clawback", cb.name), force=True)
	pi.reload()
	frappe.msgprint(_("Franchise Purchase Invoice {0} drafted for {1}: {2} ({3}% of the commission).").format(
		pi.name, app.franchise, frappe.format(pi.net_total, "Currency"), flt(pct)), alert=True)
	return pi


# ---------------------------------------------------------------- clawback: recover the franchise's share

def recover_on_clawback(clawback, force=False):
	"""automation.on_clawback_created (and a clawback leaving Disputed / Waived): take the franchise's share of the
	clawback back from them, once. Disputed and Waived clawbacks wait, as in the Franchise Settlement."""
	if clawback.recovery_status in CLAWBACK_SKIP:
		return None
	if clawback.erpnext_purchase_invoice and not force:
		return None  # already taken back
	app = frappe.db.get_value("Loan Application", clawback.loan_application,
	                          ["name", "business_channel", "franchise", "purchase_invoice"], as_dict=True)
	if not app or app.business_channel not in CHANNELS or not app.purchase_invoice:
		return None
	pct = share_percent(app.business_channel)
	amount = flt(flt(clawback.clawback_amount) * pct / 100, 2)
	if amount <= 0 or not frappe.db.exists("Purchase Invoice", app.purchase_invoice):
		return None
	pi = frappe.get_doc("Purchase Invoice", app.purchase_invoice)
	if pi.docstatus == 2:
		return None
	marker = f"[{clawback.commission_calculation}]"
	if pi.docstatus == 0:  # not booked yet: lower the line for that commission
		row = next((r for r in pi.items if marker in (r.description or "")), None)
		if not row:
			return None
		cut = min(amount, flt(row.rate))
		row.rate = flt(flt(row.rate) - cut, 2)
		row.description = (row.description or "") + _(" | less {0} clawed back ({1})").format(frappe.format(cut, "Currency"), clawback.name)
		pi.flags.ignore_permissions = True
		pi.save()
		frappe.db.set_value("Loan Application", app.name, "purchase_invoice_amount", pi.grand_total, update_modified=False)
		target = pi.name
		msg = _("Franchise Purchase Invoice {0} reduced by {1} for clawback {2}.")
	else:  # already booked: a Debit Note against it
		dn = frappe.new_doc("Purchase Invoice")
		dn.update({
			"company": pi.company, "supplier": pi.supplier, "posting_date": nowdate(), "bill_date": nowdate(),
			"is_return": 1, "return_against": pi.name, "apply_tds": 0,
			"remarks": _("Debit Note: franchise share ({0}%) of clawback {1} ({2}) on Loan Application {3}.").format(
				flt(pct), clawback.name, _(clawback.clawback_reason), app.name),
		})
		dn.append("items", {"item_code": ITEM_CODE, "qty": -1, "rate": amount, "expense_account": expense_account(pi.company),
		                    "description": _("{0}% of clawback {1} on commission {2} {3}").format(
			                    flt(pct), frappe.format(clawback.clawback_amount, "Currency"), clawback.commission_calculation, marker)})
		dn.set_missing_values()
		if pi.taxes_and_charges:
			_apply_taxes(dn, pi.taxes_and_charges)
		dn.flags.ignore_permissions = True
		dn.insert()
		target = dn.name
		msg = _("Franchise Debit Note {0} drafted for {1} against clawback {2}.")
	frappe.db.set_value("Commission Clawback", clawback.name, "erpnext_purchase_invoice", target)
	frappe.msgprint(msg.format(target, frappe.format(amount, "Currency"), clawback.name), alert=True)
	return target


def refresh_draft_settlements(clawback):
	"""automation.on_clawback_created: a Draft settlement of the franchise picks the new clawback up at once
	(settlements further on take it when they are next saved)."""
	franchise = frappe.db.get_value("Loan Application", clawback.loan_application, "franchise")
	if not franchise:
		return
	for name in frappe.get_all("Franchise Settlement", {"franchise": franchise, "settlement_status": "Draft",
	                                                    "settlement_period_to": (">=", clawback.clawback_date)}, pluck="name"):
		frappe.get_doc("Franchise Settlement", name).save(ignore_permissions=True)
