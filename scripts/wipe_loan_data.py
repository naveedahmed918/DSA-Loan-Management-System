"""Delete every Loan Lead, Loan Customer, Loan Application and every transaction hanging off them on one site.

Masters (lenders, products, schemes, slabs, branches, franchises), employees and users are kept.
Run:  cd ~/frappe/frappe-bench-v15/sites && ../env/bin/python ../apps/dsa_loan/scripts/wipe_loan_data.py dsaloan.localhost
All-or-nothing: commits only if every step succeeded.
"""
import sys

import frappe

# parents first in the list, deleted in reverse dependency order below
LOAN_DTS = ["Commission Clawback", "Franchise Settlement", "Lender Payout Statement", "Commission Invoice",
            "Commission Calculation", "Loan Disbursement", "Document Checklist", "Loan Application", "Loan Customer",
            "Loan Lead", "ITR Data", "Form 16 Data"]
SERIES = ["LEAD-", "CUST-", "LAPP-", "DOC-", "DISB-", "COMM-", "CIN-", "CLB-", "LPS-", "FST-", "ACC-SINV-"]


def names(dt):
	return frappe.get_all(dt, pluck="name") if frappe.db.table_exists(dt) else []


def delete_rows(dt, field, values, extra=""):
	if not values:
		return 0
	n = frappe.db.sql(f"select count(*) from `tab{dt}` where `{field}` in %(v)s {extra}", {"v": tuple(values)})[0][0]
	frappe.db.sql(f"delete from `tab{dt}` where `{field}` in %(v)s {extra}", {"v": tuple(values)})
	return n


def delete_docs(dt, docnames, report):
	"""Delete documents of one doctype with their child rows and their history/attachments."""
	if not docnames:
		return
	for tf in frappe.get_meta(dt).get_table_fields():
		report[f"  {tf.options} (rows of {dt})"] = delete_rows(tf.options, "parent", docnames, f"and parenttype = '{dt}'")
	report[dt] = delete_rows(dt, "name", docnames)
	report[f"  Version/Comment/etc. of {dt}"] = sum((
		delete_rows("Version", "docname", docnames, f"and ref_doctype = '{dt}'"),
		delete_rows("Comment", "reference_name", docnames, f"and reference_doctype = '{dt}'"),
		delete_rows("ToDo", "reference_name", docnames, f"and reference_type = '{dt}'"),
		delete_rows("DocShare", "share_name", docnames, f"and share_doctype = '{dt}'"),
		delete_rows("Notification Log", "document_name", docnames, f"and document_type = '{dt}'"),
		delete_rows("File", "attached_to_name", docnames, f"and attached_to_doctype = '{dt}'"),
		delete_rows("Activity Log", "reference_name", docnames, f"and reference_doctype = '{dt}'"),
	))
	frappe.db.sql("delete from `__global_search` where doctype = %s and name in %s", (dt, tuple(docnames)))


def run():
	report = {}
	loan = {dt: names(dt) for dt in LOAN_DTS}

	# lender Sales Invoices raised for loan applications (current ones are linked; older ones name the application in remarks)
	linked = set(frappe.get_all("Loan Application", {"sales_invoice": ("is", "set")}, pluck="sales_invoice"))
	linked |= set(frappe.get_all("Commission Invoice", {"erpnext_sales_invoice": ("is", "set")}, pluck="erpnext_sales_invoice"))
	by_remark = set(frappe.get_all("Sales Invoice", {"remarks": ("like", "DSA commission for Loan Application%")}, pluck="name"))
	sinv = sorted(linked | by_remark)

	# emails kept for those documents
	refs = [(dt, n) for dt in LOAN_DTS for n in loan[dt]] + [("Sales Invoice", n) for n in sinv]
	comms = set()
	for dt in LOAN_DTS + ["Sales Invoice"]:
		docnames = loan.get(dt) or (sinv if dt == "Sales Invoice" else [])
		if docnames:
			comms |= set(frappe.get_all("Communication", {"reference_doctype": dt, "reference_name": ("in", docnames)}, pluck="name"))
	comms = sorted(comms)
	queue = frappe.get_all("Email Queue", {"communication": ("in", comms)}, pluck="name") if comms else []
	report["Email Queue Recipient"] = delete_rows("Email Queue Recipient", "parent", queue)
	report["Email Queue"] = delete_rows("Email Queue", "name", queue)
	report["Communication Link"] = delete_rows("Communication Link", "parent", comms)
	report["Communication"] = delete_rows("Communication", "name", comms)
	# links from other emails that point at the deleted records
	for dt in LOAN_DTS:
		if loan[dt]:
			delete_rows("Communication Link", "link_name", loan[dt], f"and link_doctype = '{dt}'")

	# ledger rows of the Sales Invoices, then the invoices
	report["GL Entry"] = delete_rows("GL Entry", "voucher_no", sinv, "and voucher_type = 'Sales Invoice'")
	report["Payment Ledger Entry"] = delete_rows("Payment Ledger Entry", "voucher_no", sinv, "and voucher_type = 'Sales Invoice'")
	report["Payment Ledger Entry (against)"] = delete_rows("Payment Ledger Entry", "against_voucher_no", sinv,
	                                                       "and against_voucher_type = 'Sales Invoice'")
	delete_docs("Sales Invoice", sinv, report)

	for dt in LOAN_DTS:
		delete_docs(dt, loan[dt], report)

	year = frappe.utils.nowdate()[:4]
	for prefix in SERIES:
		frappe.db.sql("update tabSeries set current = 0 where name = %s", (f"{prefix}{year}-",))

	# nothing may be left behind
	left = {dt: frappe.db.count(dt) for dt in LOAN_DTS if frappe.db.table_exists(dt)}
	left["Sales Invoice (loan)"] = frappe.db.count("Sales Invoice", {"name": ("in", sinv)}) if sinv else 0
	left["GL Entry (loan SI)"] = frappe.db.count("GL Entry", {"voucher_no": ("in", sinv)}) if sinv else 0
	if any(left.values()):
		raise Exception(f"Rows left behind: {left}")

	print("Sales Invoices removed:", ", ".join(sinv))
	for k, v in report.items():
		if v:
			print(f"{k:<55} {v}")
	print("Naming series reset to 0 for:", ", ".join(p + year + "-" for p in SERIES))


frappe.init(site=sys.argv[1], sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
try:
	run()
	frappe.db.commit()
	frappe.clear_cache()
	print("\ncommitted")
except Exception:
	frappe.db.rollback()
	print("\nROLLED BACK - nothing deleted")
	raise
finally:
	frappe.destroy()
