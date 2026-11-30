"""Data for every role dashboard. One page per role, all drawn by public/js/franchise_dashboard.js:

  view        page                           role
  admin       dsa-admin-dashboard            DSA Admin / DSA Operations Manager (whole business)
  accounts    dsa-accounts-dashboard         DSA Accounts (commission, invoices, payouts, clawbacks, settlements)
  verifier    document-verifier-dashboard    Document Verifier (documents to verify, sent back, fully verified files)
  dsa_branch  dsa-branch-dashboard           DSA Branch Manager (their DSA branch)
  dsa_agent   dsa-agent-dashboard            DSA Agent (their own leads and files, or the whole branch)
  partner     franchise-partner-dashboard    Franchise Partner (every branch of their franchise)
  branch      franchise-branch-dashboard     Franchise Branch Manager
  agent       franchise-agent-dashboard      Franchise Agent

Every record is read with frappe.get_list, so the person's own permissions and User Permissions apply: a Franchise
Partner gets every branch of their franchise, a branch manager / agent only their branch. A DocType the role may not
read simply comes back empty (franchise roles never read Commission Calculation; the Verifier reads no money).
DSA Admin and System Manager may open any role's dashboard as a preview.
"""

from datetime import date

import frappe
from frappe import _
from frappe.utils import add_days, add_months, flt, formatdate, get_first_day, get_last_day, getdate, nowdate

VIEW_ROLE = {"partner": "Franchise Partner", "branch": "Franchise Branch Manager", "agent": "Franchise Agent",
             "admin": "DSA Admin", "accounts": "DSA Accounts", "verifier": "Document Verifier",
             "dsa_branch": "DSA Branch Manager", "dsa_agent": "DSA Agent"}
ALL_BRANCH_VIEWS = ("admin", "accounts", "verifier")  # every branch (permissions still apply)
DSA_VIEWS = ("dsa_branch", "dsa_agent")  # DSA-owned branches only
AGENT_VIEWS = ("agent", "dsa_agent")  # "My work" / "Whole branch" toggle
PREVIEW_ROLES = {"System Manager", "DSA Admin"}
ADMIN_ROLES = {"System Manager", "DSA Admin", "DSA Operations Manager"}  # whole-business admin dashboard
COMMISSION_OPEN = ["Calculated", "Approved", "Invoiced", "Partially Paid"]
COMMISSION_RECEIVED = ["Paid", "Partially Paid"]
PAYOUT_OPEN = ["Draft", "Pending Reconciliation", "Disputed"]
SETTLEMENT_OPEN = ["Draft", "Pending Approval", "Approved", "Partially Paid"]
INVOICE_TO_APPROVE = ["Draft", "Pending Approval"]
INVOICE_UNPAID = ["Submitted", "Partially Paid"]
CLAWBACK_OPEN = ["Pending", "Partially Recovered", "Disputed"]
LENDER_INVOICE_TROUBLE = ["Email Pending", "Failed"]
DISB_TO_CONFIRM = ["Draft", "Pending"]
DOC_STATUSES = ["Pending", "Received", "Under Verification", "Verified", "Rejected", "Resubmission Required"]
PERIODS = [("this_month", "This Month"), ("this_quarter", "This Quarter"), ("this_year", "This Year"), ("all", "All Time")]
OPEN = ["Draft", "Documents Pending", "Ready for Submission", "Submitted", "Under Review", "Query Raised", "On Hold",
        "Sanctioned", "Partially Disbursed"]
PIPELINE = OPEN + ["Disbursed"]
WITH_LENDER = ["Submitted", "Under Review", "Query Raised"]
AWAITING_DISBURSAL = ["Sanctioned", "Partially Disbursed"]
LEAD_OPEN = ["New", "Contacted", "Interested", "Qualified"]
DOC_TO_VERIFY = ["Received", "Under Verification"]
DOC_TO_REDO = ["Rejected", "Resubmission Required"]
QUEUE_LIMIT = 8


# ---------------------------------------------------------------- helpers

def _period(period):
	today = getdate(nowdate())
	if period == "this_month":
		return get_first_day(today), get_last_day(today)
	if period == "this_quarter":
		start = date(today.year, ((today.month - 1) // 3) * 3 + 1, 1)
		return start, get_last_day(add_months(start, 2))
	if period == "this_year":
		return date(today.year, 1, 1), date(today.year, 12, 31)
	return None, None


def _in(value, start, end):
	return start is None or (value and start <= getdate(value) <= end)


def _list(doctype, fields, filters=None, order_by="creation desc"):
	if not frappe.has_permission(doctype, "read"):
		return []
	return frappe.get_list(doctype, fields=fields, filters=filters or {}, order_by=order_by, limit_page_length=0)


def _names(rows):
	return [r.name for r in rows]


def _sum(rows, field):
	return flt(sum(flt(r.get(field)) for r in rows), 2)


def _counts(rows, field, order):
	counts = {}
	for r in rows:
		counts[r.get(field)] = counts.get(r.get(field), 0) + 1
	return [{"label": k, "value": counts[k]} for k in order if counts.get(k)]


def _by(rows, key, value_field=None):
	out = {}
	for r in rows:
		out[r.get(key) or _("Not set")] = out.get(r.get(key) or _("Not set"), 0) + (flt(r.get(value_field)) if value_field else 1)
	return [{"label": k, "value": flt(v, 2)} for k, v in sorted(out.items(), key=lambda kv: -kv[1])]


def _employee_names(ids):
	ids = [i for i in set(ids) if i]
	if not ids:
		return {}
	return dict(frappe.get_all("Employee", {"name": ("in", ids)}, ["name", "employee_name"], as_list=True))


def _app_row(a, extra=None):
	row = {"doctype": "Loan Application", "name": a.name, "title": a.customer_name or a.name,
	       "sub": " · ".join(filter(None, [a.loan_type, a.lender, a.dsa_branch])), "status": a.final_status,
	       "amount": flt(a.sanctioned_amount) or flt(a.requested_loan_amount)}
	row.update(extra or {})
	return row


# ---------------------------------------------------------------- data

class Scope:
	"""The branches (and franchises) this person may see, and their records."""

	def __init__(self, view, period, mine):
		self.view, self.period, self.mine = view, period, mine
		self.start, self.end = _period(period)
		self.user = frappe.session.user
		branch_filter = ({} if view in ALL_BRANCH_VIEWS else {"franchise": ("is", "not set")} if view in DSA_VIEWS
		                 else {"franchise": ("is", "set")})
		self.branches = _list("DSA Branch", ["name", "branch_name", "franchise", "branch_manager"], branch_filter,
		                      order_by="name asc")
		self.branch_names = _names(self.branches)
		self.franchises = sorted({b.franchise for b in self.branches if b.franchise})
		f = {"dsa_branch": ("in", self.branch_names or [""])}
		self.apps = _list("Loan Application", [
			"name", "customer_name", "application_date", "final_status", "lender", "loan_type", "business_channel",
			"dsa_branch", "assigned_agent", "requested_loan_amount", "sanctioned_amount", "sanction_date",
			"sanction_valid_until", "loan_lead", "owner", "invoice_status", "invoice_amount", "invoice_error"], f)
		self.leads = _list("Loan Lead", [
			"name", "customer_name", "lead_title", "lead_status", "lead_date", "next_follow_up_date", "loan_type",
			"estimated_loan_amount", "dsa_branch", "owner"], f)
		self.disb = _list("Loan Disbursement", [
			"name", "loan_application", "lender", "dsa_branch", "disbursement_date", "current_disbursement_amount"],
			dict(f, disbursement_status="Confirmed"), order_by="disbursement_date desc")
		self.checklists = _list("Document Checklist", ["name", "loan_application", "applicant", "dsa_branch", "owner"], f)
		if mine:  # agent's own work: what they created
			self.apps = [a for a in self.apps if a.owner == self.user]
			self.leads = [x for x in self.leads if x.owner == self.user]
			own_apps = set(_names(self.apps))
			self.disb = [d for d in self.disb if d.loan_application in own_apps]
			self.checklists = [c for c in self.checklists if c.loan_application in own_apps or c.owner == self.user]
		self.rows = frappe.get_all("Document Checklist Item",
			{"parenttype": "Document Checklist", "parent": ("in", _names(self.checklists) or [""])},
			["parent", "document_name", "document_status"]) if self.checklists else []
		disbursed_total = {}
		for d in self.disb:
			disbursed_total[d.loan_application] = disbursed_total.get(d.loan_application, 0) + flt(d.current_disbursement_amount)
		self.disbursed_total = disbursed_total

	# period filters
	def p_apps(self):
		return [a for a in self.apps if _in(a.application_date, self.start, self.end)]

	def p_leads(self):
		return [x for x in self.leads if _in(x.lead_date, self.start, self.end)]

	def p_disb(self):
		return [d for d in self.disb if _in(d.disbursement_date, self.start, self.end)]

	def p_sanctioned(self):
		return [a for a in self.apps if a.sanction_date and _in(a.sanction_date, self.start, self.end)]

	def open_apps(self):
		return [a for a in self.apps if a.final_status in OPEN]

	def balance(self, a):
		return flt(flt(a.sanctioned_amount) - self.disbursed_total.get(a.name, 0), 2)

	def awaiting(self):
		return [a for a in self.apps if a.final_status in AWAITING_DISBURSAL and self.balance(a) > 0]

	def pipeline(self):
		return _counts([a for a in self.apps if a.final_status in PIPELINE], "final_status", PIPELINE)

	def checklist_queue(self, statuses):
		"""Checklists with rows in `statuses`, with the count and the document names."""
		by_parent = {}
		for r in self.rows:
			if r.document_status in statuses:
				by_parent.setdefault(r.parent, []).append(r.document_name)
		cl = {c.name: c for c in self.checklists}
		names = dict(frappe.get_all("Loan Customer", {"name": ("in", [c.applicant for c in self.checklists] or [""])},
		                            ["name", "customer_name"], as_list=True))
		out = [{"doctype": "Document Checklist", "name": p, "title": names.get(cl[p].applicant, cl[p].applicant),
		        "sub": ", ".join(docs[:3]) + (f" +{len(docs) - 3}" if len(docs) > 3 else ""), "count": len(docs)}
		       for p, docs in by_parent.items() if p in cl]
		return sorted(out, key=lambda x: -x["count"])

	def follow_ups(self):
		today = getdate(nowdate())
		due = [x for x in self.leads if x.lead_status in LEAD_OPEN and x.next_follow_up_date
		       and getdate(x.next_follow_up_date) <= today]
		return [{"doctype": "Loan Lead", "name": x.name, "title": x.customer_name, "sub": f"{x.lead_status} · {x.loan_type}",
		         "date": str(x.next_follow_up_date), "overdue": getdate(x.next_follow_up_date) < today}
		        for x in sorted(due, key=lambda x: x.next_follow_up_date)]

	def settlements(self):
		rows = _list("Franchise Settlement", ["name", "settlement_number", "franchise", "settlement_period_from",
		                                      "settlement_period_to", "settlement_status", "franchise_share_amount", "net_payable"],
		             {"franchise": ("in", self.franchises or [""])}, order_by="settlement_period_to desc")
		return rows

	def head(self, role):
		franchise_names = dict(frappe.get_all("Franchise", {"name": ("in", self.franchises or [""])},
		                                      ["name", "franchise_name"], as_list=True))
		return {
			"user": frappe.utils.get_fullname(self.user), "role": role,
			"franchises": [franchise_names.get(f, f) for f in self.franchises],
			"branches": [f"{b.branch_name} ({b.name})" for b in self.branches],
			"period": self.period, "periods": [{"value": v, "label": _(l)} for v, l in PERIODS],
			"from": str(self.start) if self.start else None, "to": str(self.end) if self.end else None,
		}


def _kpi(key, label, value, kind="count", hint=None, route=None):
	return {"key": key, "label": label, "value": value, "kind": kind, "hint": hint, "route": route}


def _route(doctype, filters):
	return {"doctype": doctype, "filters": filters}


def partner(s):
	apps, leads, sanc, disb = s.p_apps(), s.p_leads(), s.p_sanctioned(), s.p_disb()
	settlements = s.settlements()
	paid = [x for x in settlements if x.settlement_status == "Paid" and _in(x.settlement_period_to, s.start, s.end)]
	due = [x for x in settlements if x.settlement_status not in ("Paid", "Cancelled")]
	converted = [x for x in leads if x.lead_status == "Converted"]
	kpis = [
		_kpi("leads", _("New leads"), len(leads), route=_route("Loan Lead", {})),
		_kpi("apps", _("Applications"), len(apps), route=_route("Loan Application", {})),
		_kpi("conversion", _("Lead conversion"), round(len(converted) * 100 / len(leads)) if leads else 0, "percent",
		     _("{0} of {1} leads converted").format(len(converted), len(leads))),
		_kpi("sanctioned", _("Sanctioned"), _sum(sanc, "sanctioned_amount"), "money", _("{0} loans").format(len(sanc))),
		_kpi("disbursed", _("Disbursed"), _sum(disb, "current_disbursement_amount"), "money",
		     _("{0} payments").format(len(disb)), _route("Loan Disbursement", {"disbursement_status": "Confirmed"})),
		_kpi("earned", _("Settlement received"), _sum(paid, "net_payable"), "money", _("Paid to your franchise"),
		     _route("Franchise Settlement", {"settlement_status": "Paid"})),
		_kpi("due", _("Settlement due"), _sum(due, "net_payable"), "money", _("{0} not paid yet").format(len(due)),
		     _route("Franchise Settlement", {"settlement_status": ("not in", ["Paid", "Cancelled"])})),
	]
	managers = _employee_names([b.branch_manager for b in s.branches])
	branch_rows = []
	for b in s.branches:
		bapps = [a for a in s.apps if a.dsa_branch == b.name]
		branch_rows.append({
			"doctype": "DSA Branch", "name": b.name, "title": b.branch_name, "manager": managers.get(b.branch_manager, ""),
			"leads": len([x for x in leads if x.dsa_branch == b.name]),
			"apps": len([a for a in apps if a.dsa_branch == b.name]),
			"open": len([a for a in bapps if a.final_status in OPEN]),
			"sanctioned": _sum([a for a in sanc if a.dsa_branch == b.name], "sanctioned_amount"),
			"disbursed": _sum([d for d in disb if d.dsa_branch == b.name], "current_disbursement_amount"),
		})
	return {
		"kpis": kpis,
		"branches": branch_rows,
		"pipeline": s.pipeline(),
		"lenders": _by(disb, "lender", "current_disbursement_amount"),
		"channels": _by([dict(d, channel=next((a.business_channel for a in s.apps if a.name == d.loan_application), None))
		                 for d in disb], "channel", "current_disbursement_amount"),
		"settlements": [{"doctype": "Franchise Settlement", "name": x.name, "title": x.settlement_number,
		                 "sub": f"{formatdate(x.settlement_period_from)} → {formatdate(x.settlement_period_to)}",
		                 "status": x.settlement_status, "amount": flt(x.net_payable)} for x in settlements[:QUEUE_LIMIT]],
		"recent": [_app_row(a) for a in s.apps[:QUEUE_LIMIT]],
	}


def branch(s):
	disb, sanc = s.p_disb(), s.p_sanctioned()
	ready = [a for a in s.apps if a.final_status == "Ready for Submission"]
	queries = [a for a in s.apps if a.final_status == "Query Raised"]
	with_lender = [a for a in s.apps if a.final_status in WITH_LENDER]
	awaiting = s.awaiting()
	soon = add_days(nowdate(), 15)
	expiring = [a for a in awaiting if a.sanction_valid_until and getdate(a.sanction_valid_until) <= getdate(soon)]
	verify = s.checklist_queue(DOC_TO_VERIFY)
	redo = s.checklist_queue(DOC_TO_REDO)
	kpis = [
		_kpi("open", _("Open files"), len(s.open_apps()), route=_route("Loan Application", {"final_status": ("in", OPEN)})),
		_kpi("ready", _("Ready to submit"), len(ready), hint=_("Send to the lender"),
		     route=_route("Loan Application", {"final_status": "Ready for Submission"})),
		_kpi("lender", _("With lender"), len(with_lender), hint=_("{0} with a query").format(len(queries)),
		     route=_route("Loan Application", {"final_status": ("in", WITH_LENDER)})),
		_kpi("awaiting", _("Awaiting disbursal"), flt(sum(s.balance(a) for a in awaiting), 2), "money",
		     _("{0} sanctioned loans").format(len(awaiting)),
		     _route("Loan Application", {"final_status": ("in", AWAITING_DISBURSAL)})),
		_kpi("disbursed", _("Disbursed"), _sum(disb, "current_disbursement_amount"), "money",
		     _("{0} payments in the period").format(len(disb))),
		_kpi("verify", _("Documents to verify"), sum(x["count"] for x in verify), hint=_("Received, not yet verified")),
	]
	agents = _employee_names([a.assigned_agent for a in s.apps])
	team = {}
	for a in s.apps:
		t = team.setdefault(a.assigned_agent or "", {"title": agents.get(a.assigned_agent, _("Not assigned")),
		                                             "apps": 0, "open": 0, "disbursed": 0})
		t["apps"] += 1 if _in(a.application_date, s.start, s.end) else 0
		t["open"] += 1 if a.final_status in OPEN else 0
	for d in disb:
		agent = next((a.assigned_agent for a in s.apps if a.name == d.loan_application), None) or ""
		if agent in team:
			team[agent]["disbursed"] += flt(d.current_disbursement_amount)
	return {
		"kpis": kpis,
		"queues": [
			{"key": "ready", "title": _("Ready to submit to the lender"), "empty": _("Nothing waiting to be submitted."),
			 "items": [_app_row(a) for a in ready[:QUEUE_LIMIT]]},
			{"key": "queries", "title": _("Lender queries to answer"), "empty": _("No open queries."),
			 "items": [_app_row(a) for a in queries[:QUEUE_LIMIT]]},
			{"key": "awaiting", "title": _("Sanctioned - record the disbursement"), "empty": _("No sanctioned loan waiting."),
			 "items": [_app_row(a, {"amount": s.balance(a), "amount_label": _("left")}) for a in awaiting[:QUEUE_LIMIT]]},
			{"key": "expiring", "title": _("Sanctions expiring in 15 days"), "empty": _("No sanction is about to expire."),
			 "warn": True, "items": [_app_row(a, {"date": str(a.sanction_valid_until)}) for a in expiring[:QUEUE_LIMIT]]},
			{"key": "verify", "title": _("Documents waiting for verification"), "empty": _("Every received document is verified."),
			 "items": verify[:QUEUE_LIMIT]},
			{"key": "redo", "title": _("Documents to collect again"), "empty": _("No rejected documents."), "warn": True,
			 "items": redo[:QUEUE_LIMIT]},
			{"key": "followups", "title": _("Lead follow-ups due"), "empty": _("No follow-up due today."),
			 "items": s.follow_ups()[:QUEUE_LIMIT]},
		],
		"pipeline": s.pipeline(),
		"team": sorted(team.values(), key=lambda t: -t["open"]),
		"disbursements": [{"doctype": "Loan Disbursement", "name": d.name, "title": next(
			(a.customer_name for a in s.apps if a.name == d.loan_application), d.loan_application),
			"sub": f"{d.lender} · {formatdate(d.disbursement_date)}", "amount": flt(d.current_disbursement_amount)}
			for d in s.disb[:QUEUE_LIMIT]],
		"settlements": [{"doctype": "Franchise Settlement", "name": x.name, "title": x.settlement_number,
		                 "sub": f"{formatdate(x.settlement_period_from)} → {formatdate(x.settlement_period_to)}",
		                 "status": x.settlement_status,
		                 "amount": flt(x.net_payable)} for x in s.settlements()[:4]],
	}


def agent(s):
	open_leads = [x for x in s.leads if x.lead_status in LEAD_OPEN]
	follow = s.follow_ups()
	in_progress = [a for a in s.apps if a.final_status in OPEN]
	upload = s.checklist_queue(["Pending"])
	redo = s.checklist_queue(DOC_TO_REDO)
	disb = s.p_disb()
	waiting_on_me = [a for a in s.apps if a.final_status in ("Draft", "Documents Pending")]
	kpis = [
		_kpi("leads", _("Open leads"), len(open_leads), hint=_("{0} new").format(len([x for x in open_leads if x.lead_status == "New"])),
		     route=_route("Loan Lead", {"lead_status": ("in", LEAD_OPEN)})),
		_kpi("follow", _("Follow-ups due"), len(follow), hint=_("{0} overdue").format(len([f for f in follow if f["overdue"]]))),
		_kpi("progress", _("Files in progress"), len(in_progress), route=_route("Loan Application", {"final_status": ("in", OPEN)})),
		_kpi("upload", _("Documents to upload"), sum(x["count"] for x in upload), hint=_("Rows still Pending")),
		_kpi("redo", _("Documents to redo"), sum(x["count"] for x in redo), hint=_("Rejected by the verifier")),
		_kpi("disbursed", _("Loans paid out"), len(disb), hint=_("Disbursements in the period")),
	]
	return {
		"kpis": kpis,
		"queues": [
			{"key": "followups", "title": _("Call today"), "empty": _("No follow-up due. Set Next Follow Up Date on your leads."),
			 "items": follow[:QUEUE_LIMIT]},
			{"key": "new", "title": _("New leads to contact"), "empty": _("No new leads."),
			 "items": [{"doctype": "Loan Lead", "name": x.name, "title": x.customer_name, "sub": f"{x.loan_type} · {formatdate(x.lead_date)}",
			            "amount": flt(x.estimated_loan_amount)} for x in open_leads if x.lead_status == "New"][:QUEUE_LIMIT]},
			{"key": "waiting", "title": _("Files waiting on you"), "empty": _("No file in Draft or Documents Pending."),
			 "items": [_app_row(a) for a in waiting_on_me[:QUEUE_LIMIT]]},
			{"key": "upload", "title": _("Documents to upload"), "empty": _("Every document is uploaded."),
			 "items": upload[:QUEUE_LIMIT]},
			{"key": "redo", "title": _("Documents to collect again"), "empty": _("Nothing was rejected."), "warn": True,
			 "items": redo[:QUEUE_LIMIT]},
		],
		"pipeline": s.pipeline(),
		"leads": _counts(s.leads, "lead_status", LEAD_OPEN + ["Converted", "Not Interested", "Lost"]),
	}


def _months(n=6):
	"""The last n calendar months, oldest first, as (first_day, label)."""
	first = get_first_day(nowdate())
	return [(get_first_day(add_months(first, -i)), getdate(add_months(first, -i)).strftime("%b %Y")) for i in range(n - 1, -1, -1)]


def admin(s):
	"""Whole business: every branch (DSA and franchise), loans, commission, payouts and settlements."""
	apps, leads, sanc, disb = s.p_apps(), s.p_leads(), s.p_sanctioned(), s.p_disb()
	calcs = [c for c in _list("Commission Calculation", ["name", "loan_application", "lender", "dsa_branch", "calculation_date",
	                                                      "calculation_status", "gross_commission", "net_commission"])
	         if c.calculation_status != "Reversed"]
	p_calcs = [c for c in calcs if _in(c.calculation_date, s.start, s.end)]
	received = [c for c in p_calcs if c.calculation_status in COMMISSION_RECEIVED]
	outstanding = [c for c in calcs if c.calculation_status in COMMISSION_OPEN]
	to_approve = [c for c in calcs if c.calculation_status == "Calculated"]
	payouts = _list("Lender Payout Statement", ["name", "statement_number", "lender", "period_from", "period_to",
	                                            "reconciliation_status", "total_expected_commission", "actual_received_amount"],
	                order_by="period_to desc")
	open_payouts = [p for p in payouts if p.reconciliation_status in PAYOUT_OPEN]
	settlements = _list("Franchise Settlement", ["name", "settlement_number", "franchise", "settlement_period_from",
	                                             "settlement_period_to", "settlement_status", "net_payable"],
	                    order_by="settlement_period_to desc")
	to_pay = [x for x in settlements if x.settlement_status in SETTLEMENT_OPEN]
	awaiting = s.awaiting()
	soon = getdate(add_days(nowdate(), 15))
	expiring = [a for a in awaiting if a.sanction_valid_until and getdate(a.sanction_valid_until) <= soon]
	ready = [a for a in s.apps if a.final_status == "Ready for Submission"]
	queries = [a for a in s.apps if a.final_status == "Query Raised"]
	verify = s.checklist_queue(DOC_TO_VERIFY)
	converted = [x for x in leads if x.lead_status == "Converted"]
	customers = dict(frappe.get_all("Loan Application", {"name": ("in", [c.loan_application for c in to_approve] or [""])},
	                                ["name", "customer_name"], as_list=True))

	kpis = [
		_kpi("leads", _("New leads"), len(leads), hint=_("{0}% converted").format(round(len(converted) * 100 / len(leads)) if leads else 0),
		     route=_route("Loan Lead", {})),
		_kpi("apps", _("Applications"), len(apps), hint=_("{0} open files").format(len(s.open_apps())),
		     route=_route("Loan Application", {})),
		_kpi("sanctioned", _("Sanctioned"), _sum(sanc, "sanctioned_amount"), "money", _("{0} loans").format(len(sanc))),
		_kpi("disbursed", _("Disbursed"), _sum(disb, "current_disbursement_amount"), "money", _("{0} payments").format(len(disb)),
		     _route("Loan Disbursement", {"disbursement_status": "Confirmed"})),
		_kpi("earned", _("Commission earned"), _sum(p_calcs, "gross_commission"), "money",
		     _("Gross, on {0} disbursements").format(len(p_calcs)), _route("Commission Calculation", {})),
		_kpi("received", _("Commission received"), _sum(received, "gross_commission"), "money", _("Paid by the lenders"),
		     _route("Commission Calculation", {"calculation_status": ("in", COMMISSION_RECEIVED)})),
		_kpi("outstanding", _("Commission outstanding"), _sum(outstanding, "gross_commission"), "money",
		     _("{0} not paid yet").format(len(outstanding)),
		     _route("Commission Calculation", {"calculation_status": ("in", COMMISSION_OPEN)})),
		_kpi("settle", _("Franchise payouts due"), _sum(to_pay, "net_payable"), "money", _("{0} settlements").format(len(to_pay)),
		     _route("Franchise Settlement", {"settlement_status": ("in", SETTLEMENT_OPEN)})),
	]
	managers = _employee_names([b.branch_manager for b in s.branches])
	franchise_names = dict(frappe.get_all("Franchise", ["name", "franchise_name"], as_list=True))
	branch_rows = []
	for b in s.branches:
		branch_rows.append({
			"doctype": "DSA Branch", "name": b.name, "title": b.branch_name,
			"kind": _("Franchise: {0}").format(franchise_names.get(b.franchise, b.franchise)) if b.franchise else _("DSA owned"),
			"manager": managers.get(b.branch_manager, ""),
			"leads": len([x for x in leads if x.dsa_branch == b.name]),
			"apps": len([a for a in apps if a.dsa_branch == b.name]),
			"open": len([a for a in s.apps if a.dsa_branch == b.name and a.final_status in OPEN]),
			"disbursed": _sum([d for d in disb if d.dsa_branch == b.name], "current_disbursement_amount"),
			"commission": _sum([c for c in p_calcs if c.dsa_branch == b.name], "gross_commission"),
		})
	trend = []
	for start, label in _months():
		end = get_last_day(start)
		trend.append({"label": label, "value": _sum([d for d in s.disb if d.disbursement_date
		                                             and start <= getdate(d.disbursement_date) <= end], "current_disbursement_amount")})
	channel_of = {a.name: a.business_channel for a in s.apps}
	return {
		"kpis": kpis,
		"queues": [
			{"key": "ready", "title": _("Ready to submit to the lender"), "empty": _("Nothing waiting to be submitted."),
			 "items": [_app_row(a) for a in ready[:QUEUE_LIMIT]]},
			{"key": "queries", "title": _("Lender queries to answer"), "empty": _("No open queries."),
			 "items": [_app_row(a) for a in queries[:QUEUE_LIMIT]]},
			{"key": "awaiting", "title": _("Sanctioned - record the disbursement"), "empty": _("No sanctioned loan waiting."),
			 "items": [_app_row(a, {"amount": s.balance(a), "amount_label": _("left")}) for a in awaiting[:QUEUE_LIMIT]]},
			{"key": "expiring", "title": _("Sanctions expiring in 15 days"), "empty": _("No sanction is about to expire."),
			 "warn": True, "items": [_app_row(a, {"date": str(a.sanction_valid_until)}) for a in expiring[:QUEUE_LIMIT]]},
			{"key": "verify", "title": _("Documents waiting for verification"), "empty": _("Every received document is verified."),
			 "items": verify[:QUEUE_LIMIT]},
			{"key": "approve", "title": _("Commissions to approve"), "empty": _("No commission waiting for approval."),
			 "items": [{"doctype": "Commission Calculation", "name": c.name, "title": customers.get(c.loan_application, c.loan_application),
			            "sub": f"{c.lender} · {formatdate(c.calculation_date)}", "amount": flt(c.gross_commission)}
			           for c in to_approve[:QUEUE_LIMIT]]},
			{"key": "payouts", "title": _("Lender payouts to reconcile"), "empty": _("Every payout statement is reconciled."),
			 "items": [{"doctype": "Lender Payout Statement", "name": p.name, "title": f"{p.lender} · {p.statement_number}",
			            "sub": f"{formatdate(p.period_from)} → {formatdate(p.period_to)}", "status": p.reconciliation_status,
			            "amount": flt(p.total_expected_commission), "amount_label": _("expected")} for p in open_payouts[:QUEUE_LIMIT]]},
			{"key": "settle", "title": _("Franchise settlements to pay"), "empty": _("No franchise settlement is due."),
			 "items": [{"doctype": "Franchise Settlement", "name": x.name,
			            "title": f"{franchise_names.get(x.franchise, x.franchise)} · {x.settlement_number}",
			            "sub": f"{formatdate(x.settlement_period_from)} → {formatdate(x.settlement_period_to)}",
			            "status": x.settlement_status, "amount": flt(x.net_payable)} for x in to_pay[:QUEUE_LIMIT]]},
			{"key": "followups", "title": _("Lead follow-ups due"), "empty": _("No follow-up due today."),
			 "items": s.follow_ups()[:QUEUE_LIMIT]},
		],
		"branches": branch_rows,
		"pipeline": s.pipeline(),
		"trend": trend,
		"lenders": _by(disb, "lender", "current_disbursement_amount"),
		"commission_lenders": _by(p_calcs, "lender", "gross_commission"),
		"channels": _by([dict(d, channel=channel_of.get(d.loan_application)) for d in disb], "channel", "current_disbursement_amount"),
		"recent": [_app_row(a) for a in s.apps[:QUEUE_LIMIT]],
	}


def _commissions(filters=None):
	"""Commission Calculations the person may read, without reversed ones."""
	return [c for c in _list("Commission Calculation", ["name", "loan_application", "lender", "dsa_branch", "calculation_date",
	                                                     "calculation_status", "gross_commission", "net_commission"], filters)
	        if c.calculation_status != "Reversed"]


def _customer_names(app_names):
	return dict(frappe.get_all("Loan Application", {"name": ("in", list(set(app_names)) or [""])},
	                           ["name", "customer_name"], as_list=True))


def dsa_branch(s):
	"""DSA Branch Manager: the franchise branch view of their DSA branch, plus the commission it earns (this role reads
	commission; franchise roles do not) and no franchise settlements."""
	data = branch(s)
	calcs = _commissions({"dsa_branch": ("in", s.branch_names or [""])})
	p_calcs = [c for c in calcs if _in(c.calculation_date, s.start, s.end)]
	received = [c for c in p_calcs if c.calculation_status in COMMISSION_RECEIVED]
	data["kpis"].append(_kpi("commission", _("Commission earned"), _sum(p_calcs, "gross_commission"), "money",
	                         _("{0} received from lenders").format(frappe.format(_sum(received, "gross_commission"), "Currency")),
	                         _route("Commission Calculation", {})))
	data["lenders"] = _by(s.p_disb(), "lender", "current_disbursement_amount")
	data["commission_lenders"] = _by(p_calcs, "lender", "gross_commission")
	data.pop("settlements", None)
	return data


def dsa_agent(s):
	return agent(s)


def accounts(s):
	"""DSA Accounts: the money side - disbursements to confirm, commission earned and received, lender invoices,
	payout reconciliation, clawbacks and franchise settlements."""
	today = getdate(nowdate())
	disb = s.p_disb()
	calcs = _commissions()
	p_calcs = [c for c in calcs if _in(c.calculation_date, s.start, s.end)]
	received = [c for c in p_calcs if c.calculation_status in COMMISSION_RECEIVED]
	outstanding = [c for c in calcs if c.calculation_status in COMMISSION_OPEN]
	to_approve = [c for c in calcs if c.calculation_status == "Calculated"]
	to_confirm = _list("Loan Disbursement", ["name", "loan_application", "lender", "disbursement_date", "disbursement_status",
	                                         "current_disbursement_amount"],
	                   {"disbursement_status": ("in", DISB_TO_CONFIRM)}, order_by="disbursement_date asc")
	invoices = _list("Commission Invoice", ["name", "invoice_number", "lender", "invoice_type", "invoice_status",
	                                        "invoice_date", "due_date", "invoice_total"], order_by="invoice_date desc")
	inv_to_approve = [i for i in invoices if i.invoice_status in INVOICE_TO_APPROVE]
	inv_overdue = [i for i in invoices if i.invoice_status in INVOICE_UNPAID and i.due_date and getdate(i.due_date) < today]
	payouts = _list("Lender Payout Statement", ["name", "statement_number", "lender", "period_from", "period_to",
	                                            "reconciliation_status", "total_expected_commission", "actual_received_amount"],
	                order_by="period_to desc")
	open_payouts = [p for p in payouts if p.reconciliation_status in PAYOUT_OPEN]
	clawbacks = _list("Commission Clawback", ["name", "loan_application", "lender", "clawback_reason", "recovery_status",
	                                          "clawback_amount", "recovery_amount", "clawback_date"], order_by="clawback_date desc")
	open_clawbacks = [c for c in clawbacks if c.recovery_status in CLAWBACK_OPEN]
	settlements = _list("Franchise Settlement", ["name", "settlement_number", "franchise", "settlement_period_from",
	                                             "settlement_period_to", "settlement_status", "net_payable"],
	                    order_by="settlement_period_to desc")
	to_pay = [x for x in settlements if x.settlement_status in SETTLEMENT_OPEN]
	invoice_trouble = [a for a in s.apps if a.invoice_status in LENDER_INVOICE_TROUBLE]
	franchise_names = dict(frappe.get_all("Franchise", ["name", "franchise_name"], as_list=True))
	customers = _customer_names([c.loan_application for c in to_approve + open_clawbacks] + [d.loan_application for d in to_confirm])
	due_back = lambda c: flt(flt(c.clawback_amount) - flt(c.recovery_amount), 2)  # noqa: E731

	kpis = [
		_kpi("disbursed", _("Disbursed"), _sum(disb, "current_disbursement_amount"), "money", _("{0} payments").format(len(disb)),
		     _route("Loan Disbursement", {"disbursement_status": "Confirmed"})),
		_kpi("earned", _("Commission earned"), _sum(p_calcs, "gross_commission"), "money",
		     _("Gross, on {0} disbursements").format(len(p_calcs)), _route("Commission Calculation", {})),
		_kpi("received", _("Commission received"), _sum(received, "gross_commission"), "money", _("Paid by the lenders"),
		     _route("Commission Calculation", {"calculation_status": ("in", COMMISSION_RECEIVED)})),
		_kpi("outstanding", _("Commission outstanding"), _sum(outstanding, "gross_commission"), "money",
		     _("{0} not paid yet").format(len(outstanding)),
		     _route("Commission Calculation", {"calculation_status": ("in", COMMISSION_OPEN)})),
		_kpi("invoices", _("Invoices to approve"), len(inv_to_approve), hint=_("Credit / debit notes and drafts"),
		     route=_route("Commission Invoice", {"invoice_status": ("in", INVOICE_TO_APPROVE)})),
		_kpi("payouts", _("Payouts to reconcile"), len(open_payouts),
		     hint=_("{0} expected").format(frappe.format(_sum(open_payouts, "total_expected_commission"), "Currency")),
		     route=_route("Lender Payout Statement", {"reconciliation_status": ("in", PAYOUT_OPEN)})),
		_kpi("clawback", _("Clawbacks to recover"), flt(sum(due_back(c) for c in open_clawbacks), 2), "money",
		     _("{0} open").format(len(open_clawbacks)),
		     _route("Commission Clawback", {"recovery_status": ("in", CLAWBACK_OPEN)})),
		_kpi("settle", _("Franchise payouts due"), _sum(to_pay, "net_payable"), "money", _("{0} settlements").format(len(to_pay)),
		     _route("Franchise Settlement", {"settlement_status": ("in", SETTLEMENT_OPEN)})),
	]

	# lender performance (from the earlier admin dashboard v2): loans, disbursed, commission earned / received / due
	lenders = {}
	for a in s.p_apps():
		lenders.setdefault(a.lender, {"apps": 0, "disbursed": 0, "earned": 0, "received": 0, "due": 0})["apps"] += 1
	for d in disb:
		lenders.setdefault(d.lender, {"apps": 0, "disbursed": 0, "earned": 0, "received": 0, "due": 0})["disbursed"] += flt(d.current_disbursement_amount)
	for c in p_calcs:
		row = lenders.setdefault(c.lender, {"apps": 0, "disbursed": 0, "earned": 0, "received": 0, "due": 0})
		row["earned"] += flt(c.gross_commission)
		row["received"] += flt(c.gross_commission) if c.calculation_status in COMMISSION_RECEIVED else 0
	for c in outstanding:
		lenders.setdefault(c.lender, {"apps": 0, "disbursed": 0, "earned": 0, "received": 0, "due": 0})["due"] += flt(c.gross_commission)
	lender_names = dict(frappe.get_all("Lender", ["name", "lender_name"], as_list=True))
	lender_rows = sorted(({"doctype": "Lender", "name": k, "title": lender_names.get(k, k), **v} for k, v in lenders.items() if k),
	                     key=lambda r: -r["disbursed"])

	trend = []
	for start, label in _months():
		end = get_last_day(start)
		month = [c for c in calcs if c.calculation_date and start <= getdate(c.calculation_date) <= end]
		trend.append({"label": label, "value": _sum(month, "gross_commission")})

	return {
		"kpis": kpis,
		"queues": [
			{"key": "confirm", "title": _("Disbursements to confirm"), "empty": _("No disbursement waiting for confirmation."),
			 "items": [{"doctype": "Loan Disbursement", "name": d.name, "title": customers.get(d.loan_application, d.loan_application),
			            "sub": f"{d.lender} · {formatdate(d.disbursement_date)}", "status": d.disbursement_status,
			            "amount": flt(d.current_disbursement_amount)} for d in to_confirm[:QUEUE_LIMIT]]},
			{"key": "invoice", "title": _("Lender invoices not sent"), "empty": _("Every lender invoice went out."), "warn": True,
			 "items": [_app_row(a, {"status": a.invoice_status, "sub": a.invoice_error or a.lender, "amount": flt(a.invoice_amount)})
			           for a in invoice_trouble[:QUEUE_LIMIT]]},
			{"key": "approve", "title": _("Commissions to approve"), "empty": _("No commission waiting for approval."),
			 "items": [{"doctype": "Commission Calculation", "name": c.name, "title": customers.get(c.loan_application, c.loan_application),
			            "sub": f"{c.lender} · {formatdate(c.calculation_date)}", "amount": flt(c.gross_commission)}
			           for c in to_approve[:QUEUE_LIMIT]]},
			{"key": "inv_approve", "title": _("Commission invoices to approve"), "empty": _("No invoice or note waiting."),
			 "items": [{"doctype": "Commission Invoice", "name": i.name, "title": f"{i.lender} · {i.invoice_type}",
			            "sub": i.invoice_number or i.name, "status": i.invoice_status, "amount": flt(i.invoice_total)}
			           for i in inv_to_approve[:QUEUE_LIMIT]]},
			{"key": "payouts", "title": _("Lender payouts to reconcile"), "empty": _("Every payout statement is reconciled."),
			 "items": [{"doctype": "Lender Payout Statement", "name": p.name, "title": f"{p.lender} · {p.statement_number}",
			            "sub": f"{formatdate(p.period_from)} → {formatdate(p.period_to)}", "status": p.reconciliation_status,
			            "amount": flt(p.total_expected_commission), "amount_label": _("expected")} for p in open_payouts[:QUEUE_LIMIT]]},
			{"key": "clawback", "title": _("Clawbacks to recover"), "empty": _("No clawback is open."), "warn": True,
			 "items": [{"doctype": "Commission Clawback", "name": c.name, "title": customers.get(c.loan_application, c.loan_application),
			            "sub": f"{c.lender} · {_(c.clawback_reason)}", "status": c.recovery_status, "amount": due_back(c),
			            "amount_label": _("to recover")} for c in open_clawbacks[:QUEUE_LIMIT]]},
			{"key": "settle", "title": _("Franchise settlements to pay"), "empty": _("No franchise settlement is due."),
			 "items": [{"doctype": "Franchise Settlement", "name": x.name,
			            "title": f"{franchise_names.get(x.franchise, x.franchise)} · {x.settlement_number}",
			            "sub": f"{formatdate(x.settlement_period_from)} → {formatdate(x.settlement_period_to)}",
			            "status": x.settlement_status, "amount": flt(x.net_payable)} for x in to_pay[:QUEUE_LIMIT]]},
			{"key": "overdue", "title": _("Lender invoices past due"), "empty": _("No unpaid invoice is past its due date."),
			 "warn": True,
			 "items": [{"doctype": "Commission Invoice", "name": i.name, "title": f"{i.lender} · {i.invoice_number or i.name}",
			            "sub": _("Due {0}").format(formatdate(i.due_date)), "status": i.invoice_status, "amount": flt(i.invoice_total),
			            "date": str(i.due_date), "overdue": True} for i in inv_overdue[:QUEUE_LIMIT]]},
		],
		"trend": trend,
		"lender_rows": lender_rows,
		"commission_status": _counts(calcs, "calculation_status", ["Draft", "Calculated", "Approved", "Invoiced", "Partially Paid", "Paid"]),
		"commission_lenders": _by(p_calcs, "lender", "gross_commission"),
	}


def verifier(s):
	"""Document Verifier: documents received and waiting, sent back, and files whose documents are all verified."""
	apps = {a.name: a for a in s.apps}
	cl_by_app = {}
	for c in s.checklists:
		cl_by_app.setdefault(c.loan_application, []).append(c.name)
	rows_by_cl = {}
	for r in s.rows:
		rows_by_cl.setdefault(r.parent, []).append(r)

	def complete(cl):
		live = [r for r in rows_by_cl.get(cl, []) if r.document_status != "Not Applicable"]
		return bool(live) and all(r.document_status == "Verified" for r in live)

	all_verified = [a for name, a in apps.items() if cl_by_app.get(name) and all(complete(c) for c in cl_by_app[name])]
	can_move_on = [a for a in all_verified if a.final_status in ("Draft", "Documents Pending")]
	received = s.checklist_queue(["Received"])
	under = s.checklist_queue(["Under Verification"])
	redo = s.checklist_queue(DOC_TO_REDO)
	pending = s.checklist_queue(["Pending"])
	live_rows = [r for r in s.rows if r.document_status != "Not Applicable"]
	waiting_rows = [r for r in s.rows if r.document_status in DOC_TO_VERIFY]
	branch_of = {c.name: c.dsa_branch for c in s.checklists}
	branch_names = {b.name: b.branch_name for b in s.branches}
	verified = len([r for r in live_rows if r.document_status == "Verified"])

	kpis = [
		_kpi("verify", _("Waiting for you"), len([r for r in s.rows if r.document_status == "Received"]),
		     hint=_("Received, not yet checked"), route=_route("Document Checklist", {})),
		_kpi("under", _("Under verification"), len([r for r in s.rows if r.document_status == "Under Verification"]),
		     hint=_("Being checked")),
		_kpi("redo", _("Sent back"), sum(x["count"] for x in redo), hint=_("Rejected or resubmission asked")),
		_kpi("pending", _("Not uploaded yet"), sum(x["count"] for x in pending), hint=_("Still with the branch")),
		_kpi("done", _("Verified"), round(verified * 100 / len(live_rows)) if live_rows else 0, "percent",
		     _("{0} of {1} documents").format(verified, len(live_rows))),
		_kpi("complete", _("Files fully verified"), len(all_verified),
		     hint=_("{0} can move to Ready for Submission").format(len(can_move_on)),
		     route=_route("Loan Application", {"name": ("in", [a.name for a in all_verified] or [""])})),
	]
	return {
		"kpis": kpis,
		"queues": [
			{"key": "received", "title": _("Received - verify now"), "empty": _("Nothing waiting. Every received document is checked."),
			 "items": received[:QUEUE_LIMIT]},
			{"key": "under", "title": _("Under verification"), "empty": _("No document is half-way through."),
			 "items": under[:QUEUE_LIMIT]},
			{"key": "redo", "title": _("Sent back - waiting for a new copy"), "empty": _("Nothing was sent back."), "warn": True,
			 "items": redo[:QUEUE_LIMIT]},
			{"key": "complete", "title": _("All documents verified - tell the branch"),
			 "empty": _("No file is waiting to move on."),
			 "items": [_app_row(a) for a in can_move_on[:QUEUE_LIMIT]]},
		],
		"doc_status": _counts(live_rows, "document_status", DOC_STATUSES),
		"by_document": _by(waiting_rows, "document_name")[:8],
		"by_branch": _by([{"branch": branch_names.get(branch_of.get(r.parent), branch_of.get(r.parent))} for r in waiting_rows], "branch"),
		"pipeline": s.pipeline(),
	}


BUILDERS = {"partner": partner, "branch": branch, "agent": agent, "admin": admin, "accounts": accounts, "verifier": verifier,
            "dsa_branch": dsa_branch, "dsa_agent": dsa_agent}


@frappe.whitelist()
def get_dashboard(view, period="this_month", scope="mine"):
	if view not in VIEW_ROLE:
		frappe.throw(_("Unknown dashboard {0}").format(view))
	roles = set(frappe.get_roles())
	if view == "admin":
		preview = False
		if not roles & ADMIN_ROLES:
			frappe.throw(_("This dashboard is for DSA Admin and DSA Operations Manager."), frappe.PermissionError)
	else:
		preview = VIEW_ROLE[view] not in roles
	if preview and not roles & PREVIEW_ROLES:
		frappe.throw(_("This dashboard is for the {0} role.").format(VIEW_ROLE[view]), frappe.PermissionError)
	if period not in dict(PERIODS):
		period = "this_month"
	mine = view in AGENT_VIEWS and scope == "mine"
	s = Scope(view, period, mine)
	data = BUILDERS[view](s)
	role = VIEW_ROLE[view]
	if view == "admin" and "DSA Admin" not in roles and "DSA Operations Manager" in roles:
		role = "DSA Operations Manager"
	data["head"] = s.head(role)
	data["head"].update({"preview": preview, "scope": "mine" if mine else "branch",
	                     "has_own": view not in AGENT_VIEWS or bool(mine and (s.apps or s.leads))})
	return data
