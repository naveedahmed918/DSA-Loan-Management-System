"""Loan Lead gets its DSA Branch back (it limits which branch users see the lead). Existing leads take the branch of
the application made from them, else of the customer converted from them."""

import frappe


def execute():
	for lead in frappe.get_all("Loan Lead", {"dsa_branch": ("is", "not set")}, pluck="name"):
		branch = (frappe.db.get_value("Loan Application", {"loan_lead": lead, "dsa_branch": ("is", "set")}, "dsa_branch",
		                              order_by="creation desc")
		          or frappe.db.get_value("Loan Customer", {"loan_lead": lead, "dsa_branch": ("is", "set")}, "dsa_branch"))
		if branch:
			frappe.db.set_value("Loan Lead", lead, "dsa_branch", branch, update_modified=False)
