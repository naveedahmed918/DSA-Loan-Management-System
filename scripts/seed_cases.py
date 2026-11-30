"""Test data covering every case of the DSA loan flow, on this site's own masters, through the real controllers
(so all automation runs: commissions, lender invoices, payout statements, settlements, clawbacks, credit/debit notes).

People, PANs, phone numbers and emails are fictional (example.com). No email is sent: mail is muted and any queued
mail created by this run is removed before commit.
Run:  cd ~/frappe/frappe-bench-v15/sites && ../env/bin/python ../apps/dsa_loan/scripts/seed_cases.py dsaloan.localhost
Needs the master data of seed_master_and_cases.py (branches PUN-HO / NGP-01 / NSK-01, lenders SBI, HDFC, ICICI, LICHFL, BAJAJHF).
All-or-nothing; refuses to run if loan data already exists.
"""
import sys

import frappe
from frappe.utils import add_days, add_months, flt, get_first_day, get_last_day, now_datetime, nowdate

T = frappe._dict()
SAMPLE_FILE = None
log = []


def say(text):
	log.append(text)
	print(text)


def new(values):
	return frappe.get_doc(values).insert()


# business channel -> branch, franchise and staff on this site
CH = {
	"DSA": frappe._dict(channel="DSA Owned", branch="PUN-HO", franchise=None, agent="HR-EMP-00008", bm="HR-EMP-00007",
	                    city="Pune", pin="411004"),
	"FOP": frappe._dict(channel="Franchise Operated", branch="NGP-01", franchise="NGP", agent="HR-EMP-00002", bm="HR-EMP-00003",
	                    city="Nagpur", pin="440010"),
	"FOW": frappe._dict(channel="Franchise Owned", branch="NSK-01", franchise="NSK", agent="HR-EMP-00010", bm="HR-EMP-00009",
	                    city="Nashik", pin="422005"),
}


def P(name, mobile, dob, gender, marital, employment, employer, designation, income, emi, pan, aadhaar, cibil):
	return frappe._dict(name=name, mobile=mobile, dob=dob, gender=gender, marital=marital, employment=employment, employer=employer,
	                    designation=designation, income=income, emi=emi, pan=pan, aadhaar=aadhaar, cibil=cibil,
	                    email=name.lower().replace("dr ", "").replace(" ", ".") + "@example.com")


PEOPLE = {
	"vivek": P("Vivek Chavan", "9811100001", "1995-01-30", "Male", "Single", "Salaried", "Orbit Analytics", "Data Analyst", 95000, 0, "RSTPC1034C", "567834561034", 0),
	"pooja": P("Pooja Bhosale", "9811100002", "1994-11-09", "Female", "Single", "Salaried", "Sahyadri Schools", "Teacher", 72000, 0, "NPQPB6678T", "234567896678", 748),
	"aisha": P("Aisha Siddiqui", "9811100003", "1991-06-12", "Female", "Married", "Salaried", "Coastal Shipping Corp", "HR Manager", 175000, 8000, "STUPS2145D", "678945672145", 795),
	"harish": P("Harish Menon", "9811100004", "1980-09-09", "Male", "Married", "Self Employed", "Menon Travels", "Proprietor", 165000, 12000, "TUVPM3256E", "789056783256", 744),
	"kiran": P("Kiran Patwardhan", "9811100005", "1988-04-04", "Male", "Married", "Professional", "Patwardhan & Co (CA)", "Chartered Accountant", 230000, 20000, "UVWPP4367F", "890167894367", 812),
	"imran": P("Imran Shaikh", "9811100006", "1981-03-30", "Male", "Married", "Business Owner", "Shaikh Auto Parts", "Proprietor", 175000, 31000, "GHJPS3345Q", "789012343345", 731),
	"rakesh": P("Rakesh Agarwal", "9811100007", "1978-12-15", "Male", "Married", "Business Owner", "Agarwal Steel Traders", "Director", 420000, 60000, "VWXPA5478G", "901278905478", 778),
	"kavya": P("Dr Kavya Iyer", "9811100008", "1990-12-05", "Female", "Single", "Professional", "Iyer Dental Clinic", "Dentist", 210000, 48000, "EFGPI2290P", "678901232290", 642),
	"meera": P("Meera Kulkarni", "9811100009", "1992-08-14", "Female", "Married", "Salaried", "Central Hospital Trust", "Senior Nurse", 98000, 0, "JKLPK4456R", "890123454456", 754),
	"ajay": P("Ajay Kulkarni", "9811100010", "1990-05-19", "Male", "Married", "Salaried", "Nagpur Metro Rail", "Engineer", 88000, 0, "JKLPK8812A", "345612348812", 739),
	"neha": P("Neha Shah", "9811100011", "1986-09-02", "Female", "Married", "Self Employed", "Shah Interiors", "Proprietor", 240000, 0, "CDRPS5532L", "345678905532", 771),
	"karan": P("Karan Shah", "9811100012", "1984-01-25", "Male", "Married", "Salaried", "Westcoast Logistics Ltd", "Finance Manager", 160000, 9000, "CDRPS6614M", "456789016614", 802),
	"arjun": P("Arjun Mehta", "9811100013", "1989-04-18", "Male", "Married", "Salaried", "Brightline Software Pvt Ltd", "Lead Engineer", 185000, 12000, "BQXPM4821K", "234567894821", 788),
	"ganesh": P("Ganesh Jadhav", "9811100014", "1983-06-21", "Male", "Married", "Business Owner", "Jadhav Hardware", "Proprietor", 190000, 10000, "QRSPJ7789U", "234567897789", 769),
	"sanjay": P("Sanjay Rao", "9811100015", "1987-02-27", "Male", "Married", "Salaried", "Deccan Pharma Ltd", "Area Manager", 142000, 15000, "LMNPR5567S", "901234565567", 776),
	"nikhil": P("Nikhil Sawant", "9811100016", "1987-07-22", "Male", "Married", "Salaried", "Vidarbha Power Ltd", "Engineer", 110000, 0, "WXYPS6589H", "567889016589", 765),
	"smita": P("Smita Sawant", "9811100017", "1990-03-08", "Female", "Married", "Salaried", "Nagpur University", "Lecturer", 80000, 0, "WXYPS7690J", "234590127690", 790),
	"divya": P("Divya Rao", "9811100018", "1989-10-03", "Female", "Married", "Salaried", "Pune Public School", "Teacher", 65000, 0, "LMNPR9923B", "456723459923", 781),
	"farhan": P("Farhan Qureshi", "9811100019", "1985-02-11", "Male", "Married", "Salaried", "Konkan Railways", "Station Manager", 120000, 5000, "XYZPQ1122K", "678912341122", 781),
}


# ----------------------------------------------------------------- helpers
def lender_branch(lender, city):
	return (frappe.db.get_value("Lender Branch", {"lender": lender, "city": city})
	        or frappe.db.get_value("Lender Branch", {"lender": lender}))


def customer_details(cust, p, kyc="Verified", consent=True):
	doc = frappe.get_doc("Loan Customer", cust)
	doc.update({"date_of_birth": p.dob, "gender": p.gender, "marital_status": p.marital, "customer_category": "Resident Individual",
	            "employment_type": p.employment, "employer_business_name": p.employer, "designation": p.designation,
	            "monthly_income": p.income, "existing_emi": p.emi, "pan": p.pan, "kyc_status": kyc})
	if consent:
		doc.aadhaar_number = p.aadhaar
		if p.cibil:
			doc.update({"cibil_score": p.cibil, "cibil_report_date": add_days(T.today, -7)})
	doc.save()
	return doc.name


def new_customer(key, ch, kyc="Verified"):
	p = PEOPLE[key]
	c = new({"doctype": "Loan Customer", "customer_name": p.name, "mobile_number": p.mobile, "email": p.email,
	         "dsa_branch": ch.branch, "kyc_status": "Pending"}).name
	return customer_details(c, p, kyc)


def co_row(cust, rel="Spouse", income=0):
	return {"applicant": cust, "relationship_with_primary": rel, "is_income_considered": 1 if income else 0,
	        "monthly_income": income, "kyc_status": "Verified"}


def is_income_row(name):
	n = name.lower()
	return any(k in n for k in ("salary", "form 16", "itr", "income tax", "business", "profit", "gst", "balance sheet", "udyam"))


def is_salaried_row(name):
	n = name.lower()
	return "salary" in n or "form 16" in n or "employment" in n or "appointment" in n


def fill_documents(app, cust, employment, level="verified", statuses=None):
	"""level: 'verified' every relevant row Verified; 'received' rows Received (file attached, not yet verified);
	'kyc' only KYC rows; 'none' leave Pending. statuses: {row name part: (status, remark)} overrides."""
	cl = frappe.get_doc("Document Checklist", {"loan_application": app, "applicant": cust})
	for row in cl.documents:
		if row.document_status == "Not Applicable":
			continue
		override = next((v for k, v in (statuses or {}).items() if k.lower() in row.document_name.lower()), None)
		salaried_doc, income_doc = is_salaried_row(row.document_name), is_income_row(row.document_name)
		if override:
			row.document_status = override[0]
			if override[0] in ("Received", "Verified", "Rejected", "Resubmission Required", "Under Verification"):
				row.document_file = SAMPLE_FILE
			if hasattr(row, "remarks"):
				row.remarks = override[1]
		elif income_doc and ((employment == "Salaried") != salaried_doc):
			row.document_status = "Not Applicable"  # salary papers for the self-employed / ITRs for the salaried
		elif level == "none" or (level == "kyc" and income_doc):
			continue
		else:
			row.document_file = SAMPLE_FILE
			row.document_status = "Verified" if level in ("verified", "kyc") else "Received"
	cl.save()


def move(app, *statuses, **values):
	for st in statuses:
		app.reload()
		if st == statuses[-1]:
			app.update(values)
		app.final_status = st
		app.save()


def disburse(app, amount, status="Confirmed", days_ago=0, kind_note=""):
	d = new({"doctype": "Loan Disbursement", "loan_application": app, "disbursement_date": add_days(T.today, -days_ago),
	         "disbursement_status": status, "current_disbursement_amount": amount, "beneficiary_name": "Seller / Builder (sample)",
	         "beneficiary_account_reference": "XXXX" + app[-4:], "payment_mode": "RTGS",
	         "payment_reference": f"UTRSAMPLE{app[-5:]}{frappe.db.count('Loan Disbursement', {'loan_application': app})}"})
	return d


def calc_of(disb):
	return frappe.db.get_value("Commission Calculation", {"loan_disbursement": disb})


# ----------------------------------------------------------------- the cases
def start(key, ch, lender, product, loan_type, amount, tenure, rate, purpose, ptype, pvalue, source="Walk-in",
          kyc="Verified", consent=True, co=(), scheme=None, lead_days=40):
	p = PEOPLE[key]
	from dsa_loan.dsa_loan_portal.doctype.loan_lead.loan_lead import convert_to_customer

	lead = new({"doctype": "Loan Lead", "lead_title": f"{loan_type} - {p.name}", "lead_date": add_days(T.today, -lead_days),
	            "customer_name": p.name, "mobile_number": p.mobile, "email": p.email, "city": ch.city, "lead_status": "Qualified",
	            "customer_consent": 1, "lead_source": source, "loan_type": loan_type, "estimated_loan_amount": amount,
	            "employment_type": p.employment, "dsa_branch": ch.branch})
	cust = customer_details(convert_to_customer(lead.name), p, kyc, consent)
	app = new({"doctype": "Loan Application", "application_date": add_days(T.today, -lead_days + 3), "loan_customer": cust,
	           "lender": lender, "lender_branch": lender_branch(lender, ch.city), "loan_product": product, "loan_scheme": scheme,
	           "loan_type": loan_type, "business_channel": ch.channel, "franchise": ch.franchise, "dsa_branch": ch.branch,
	           "branch_manager": ch.bm, "assigned_agent": ch.agent, "requested_loan_amount": amount,
	           "requested_tenure_months": tenure, "expected_interest_rate": rate, "loan_purpose": purpose, "property_type": ptype,
	           "property_value": pvalue, "property_address": "Sample property address", "property_city": ch.city,
	           "property_state": "Maharashtra", "property_pincode": ch.pin, "co_applicants": list(co)})
	return p, cust, app


def to_submitted(app, ref, days):
	move(app, "Documents Pending", "Ready for Submission")
	move(app, "Submitted", lender_application_number=ref, lender_submission_date=add_days(T.today, -days))


def sanction(app, amount, rate, tenure, days):
	move(app, "Sanctioned", sanction_date=add_days(T.today, -days), sanctioned_amount=amount, sanctioned_interest_rate=rate,
	     sanctioned_tenure_months=tenure, sanction_valid_until=add_months(T.today, 3))


def cases():
	A = {}
	DSA, FOP, FOW = CH["DSA"], CH["FOP"], CH["FOW"]

	# 1 Draft - no consent, KYC in progress, nothing collected
	p, c, a = start("vivek", DSA, "SBI", "SBI-HL", "Home Loan", 3500000, 240, 8.5, "Purchase - Ready Property", "Flat", 5000000,
	                source="Website", kyc="In Progress", consent=False, scheme="SBI-HL-SAL", lead_days=2)
	A["Draft"] = a.name

	# 2 Documents Pending - franchise, plot, address proof Rejected
	p, c, a = start("pooja", FOW, "ICICI", "ICICI-PP", "Plot", 2500000, 180, 8.9, "Plot Purchase", "Plot", 4000000,
	                source="Partner", kyc="Pending", lead_days=6)
	fill_documents(a.name, c, p.employment, "kyc", {"Address": ("Rejected", "Electricity bill older than 3 months; ask for a recent one.")})
	move(a, "Documents Pending")
	A["Documents Pending"] = a.name

	# 3 Ready for Submission - all verified
	p, c, a = start("aisha", FOP, "HDFC", "HDFC-HL", "Home Loan", 7000000, 300, 8.9, "Purchase - Ready Property", "Flat", 10000000,
	                source="Referral", scheme="HDFC-HL-SAL", lead_days=10)
	fill_documents(a.name, c, p.employment)
	move(a, "Documents Pending", "Ready for Submission")
	A["Ready for Submission"] = a.name

	# 4 Submitted - self-employed, received not yet verified
	p, c, a = start("harish", DSA, "BAJAJHF", "BAJAJHF-HL", "Home Loan", 4000000, 240, 8.6, "Purchase - Ready Property",
	                "Independent House", 6000000, source="Advertisement", lead_days=12)
	fill_documents(a.name, c, p.employment, "received")
	to_submitted(a, "BAJAJ/PUN/2026/1188", 2)
	A["Submitted"] = a.name

	# 5 Under Review - professional, self construction
	p, c, a = start("kiran", FOW, "LICHFL", "LICHFL-HL", "Home Loan", 5000000, 240, 8.2, "Self Construction", "Villa", 7500000,
	                source="Referral", lead_days=16)
	fill_documents(a.name, c, p.employment)
	to_submitted(a, "LICHFL/NSK/26/4602", 6)
	move(a, "Under Review")
	A["Under Review"] = a.name

	# 6 Query Raised - balance transfer, bank statement Resubmission Required
	p, c, a = start("imran", FOP, "ICICI", "ICICI-BT", "Balance Transfer", 3000000, 180, 8.4, "Balance Transfer",
	                "Independent House", 5500000, source="Advertisement", lead_days=20)
	fill_documents(a.name, c, p.employment, statuses={"Bank Statement": ("Resubmission Required", "Lender wants the business current account.")})
	to_submitted(a, "ICICI/NGP/2026/0912", 8)
	move(a, "Query Raised")
	A["Query Raised"] = a.name

	# 7 Sanctioned - tranche Pending + tranche Draft
	p, c, a = start("rakesh", DSA, "HDFC", "HDFC-LAP", "Loan Against Property", 12000000, 180, 9.8, "Business Expansion",
	                "Commercial", 25000000, source="Partner", lead_days=30)
	fill_documents(a.name, c, p.employment)
	to_submitted(a, "HDFC/PUN/2026/30455", 15)
	move(a, "Under Review")
	sanction(a, 12000000, 9.75, 180, 4)
	disburse(a.name, 8000000, status="Pending")
	disburse(a.name, 4000000, status="Draft")
	A["Sanctioned"] = a.name

	# 8 Rejected - low CIBIL
	p, c, a = start("kavya", FOW, "BAJAJHF", "BAJAJHF-HL", "Home Loan", 6000000, 240, 9.1, "Purchase - Ready Property", "Flat",
	                8000000, source="Website", lead_days=25)
	fill_documents(a.name, c, p.employment)
	to_submitted(a, "BAJAJ/NSK/26/7781", 15)
	move(a, "Under Review")
	move(a, "Rejected", rejection_reason="CIBIL 642 is below the lender's cut-off and existing EMIs of Rs 48,000 push FOIR over the limit.")
	A["Rejected"] = a.name

	# 9 On Hold - spouse co-applicant
	ajay = new_customer("ajay", FOP)
	p, c, a = start("meera", FOP, "SBI", "SBI-HL", "Home Loan", 3800000, 300, 8.3, "Purchase - Under Construction", "Flat", 5000000,
	                co=[co_row(ajay)], scheme="SBI-HL-SAL", lead_days=28)
	fill_documents(a.name, c, p.employment)
	fill_documents(a.name, ajay, "Salaried", "kyc")
	to_submitted(a, "SBI/NGP/26/3307", 18)
	move(a, "Under Review")
	move(a, "On Hold")
	A["On Hold"] = a.name

	# 10 Partially Disbursed - spouse with income + father guarantor-style co-applicant, tranche 2 Failed
	karan = new_customer("karan", DSA)
	p, c, a = start("neha", DSA, "ICICI", "ICICI-HL", "Home Loan", 8500000, 300, 8.4, "Purchase - Under Construction", "Flat",
	                12000000, source="Agent", co=[co_row(karan, income=160000)], lead_days=35)
	fill_documents(a.name, c, p.employment)
	fill_documents(a.name, karan, "Salaried")
	to_submitted(a, "ICICI/PUN/26/55021", 20)
	move(a, "Under Review")
	sanction(a, 8000000, 8.35, 300, 10)
	disburse(a.name, 5000000, days_ago=3)
	disburse(a.name, 1500000, status="Failed")
	A["Partially Disbursed"] = a.name

	# 11 Disbursed - Franchise Owned, single tranche -> lender invoice
	p, c, a = start("arjun", FOW, "SBI", "SBI-HL", "Home Loan", 4500000, 240, 7.9, "Purchase - Ready Property", "Flat", 6500000,
	                source="Referral", scheme="SBI-HL-SAL", lead_days=38)
	fill_documents(a.name, c, p.employment)
	to_submitted(a, "SBI/NSK/2026/11873", 12)
	move(a, "Under Review")
	sanction(a, 4200000, 7.85, 240, 6)
	disburse(a.name, 4200000, days_ago=4)
	A["Disbursed (franchise owned)"] = a.name

	# 12 Disbursed - Franchise Operated, plot + construction, two tranches -> lender invoice
	p, c, a = start("ganesh", FOP, "LICHFL", "LICHFL-PC", "Plot + Construction", 3500000, 240, 8.1, "Plot Purchase + Construction",
	                "Plot", 5500000, source="Partner", lead_days=45)
	fill_documents(a.name, c, p.employment)
	to_submitted(a, "LICHFL/NGP/2026/12090", 25)
	sanction(a, 3500000, 8.0, 240, 21)
	disburse(a.name, 2000000, days_ago=20)
	disburse(a.name, 1500000, days_ago=2)
	A["Disbursed (two tranches)"] = a.name

	# 13 Disbursed - DSA Owned, lender later pays short
	p, c, a = start("farhan", DSA, "HDFC", "HDFC-HL", "Home Loan", 2500000, 240, 8.2, "Purchase - Ready Property", "Flat", 3500000,
	                source="Walk-in", scheme="HDFC-HL-SAL", lead_days=33)
	fill_documents(a.name, c, p.employment)
	to_submitted(a, "HDFC/PUN/2026/22410", 14)
	sanction(a, 2500000, 8.15, 240, 8)
	disburse(a.name, 2500000, days_ago=5)
	A["Disbursed (short payout)"] = a.name

	# 14 Withdrawn after sanction - spouse
	divya = new_customer("divya", FOW)
	p, c, a = start("sanjay", FOW, "HDFC", "HDFC-HL", "Home Loan", 5500000, 240, 8.3, "Purchase - Ready Property", "Flat", 8000000,
	                source="Partner", co=[co_row(divya)], scheme="HDFC-HL-SAL", lead_days=40)
	fill_documents(a.name, c, p.employment)
	fill_documents(a.name, divya, "Salaried", "kyc")
	to_submitted(a, "HDFC/NSK/26/4410", 25)
	sanction(a, 5500000, 8.25, 240, 14)
	move(a, "Withdrawn")
	A["Withdrawn"] = a.name

	# 15 Closed - disbursed earlier, foreclosed inside the clawback window (closed later, after payouts)
	smita = new_customer("smita", DSA)
	p, c, a = start("nikhil", DSA, "LICHFL", "LICHFL-HL", "Home Loan", 2800000, 180, 7.9, "Purchase - Ready Property", "Flat",
	                4000000, co=[co_row(smita)], lead_days=50)
	fill_documents(a.name, c, p.employment)
	fill_documents(a.name, smita, "Salaried", "kyc")
	to_submitted(a, "LICHFL/PUN/26/2950", 40)
	sanction(a, 2800000, 7.8, 180, 30)
	disburse(a.name, 2800000, days_ago=25)
	A["Closed"] = a.name

	# leads that did not convert + a rejected-KYC customer with no application
	for n, (who, status, src, ch, follow) in enumerate((
		("Rohan Gupta", "New", "Website", DSA, 1), ("Sneha Pillai", "Contacted", "Referral", FOP, 2),
		("Aditya Naik", "Interested", "Walk-in", FOW, 3), ("Sonal Gokhale", "Qualified", "Partner", DSA, 1),
		("Swati More", "Not Interested", "Advertisement", FOP, None), ("Lata Iyer", "Lost", "Agent", FOW, None)), 1):
		new({"doctype": "Loan Lead", "lead_title": f"Home loan enquiry - {who}", "lead_date": add_days(T.today, -n * 2),
		     "customer_name": who, "mobile_number": f"98111002{n:02d}", "email": who.lower().replace(" ", ".") + "@example.com",
		     "city": ch.city, "lead_status": status, "next_follow_up_date": add_days(T.today, follow) if follow else None,
		     "customer_consent": 1, "lead_source": src, "loan_type": "Home Loan", "estimated_loan_amount": 2500000 + n * 500000,
		     "employment_type": "Salaried", "dsa_branch": ch.branch})
	new({"doctype": "Loan Customer", "customer_name": "Test Rejected KYC", "mobile_number": "9811100099",
	     "email": "rejected.kyc@example.com", "dsa_branch": DSA.branch, "kyc_status": "Rejected"})
	return A


def money(A):
	from dsa_loan.dsa_loan_portal.automation import create_monthly_payout_statements
	company = frappe.db.get_value("Company", {})

	# payout statements for this month (the scheduler would do this on the 1st), then reconcile them differently
	made = create_monthly_payout_statements(T.month_start)
	lps = {frappe.db.get_value("Lender Payout Statement", n, "lender"): frappe.get_doc("Lender Payout Statement", n) for n in made}

	def reconcile(lender, paid_commission=None, status=None):
		s = lps.get(lender)
		if not s:
			return None
		s.reload()
		if paid_commission is not None:
			s.total_lender_commission = paid_commission
		s.actual_received_amount = flt(s.total_lender_commission) - flt(s.total_tds)
		s.payment_date, s.bank_reference = T.today, f"NEFT-SAMPLE-{lender}"
		if status:
			s.reconciliation_status = status
		s.save()
		return s

	reconcile("SBI")                                                   # Matched -> commission Paid, NSK settlement drafted
	reconcile("LICHFL")                                                # Matched -> NGP settlement drafted
	hd = lps.get("HDFC")
	if hd:
		reconcile("HDFC", paid_commission=flt(hd.total_lender_commission) - 2000)  # Partially Matched -> Debit Note
	# ICICI left Pending Reconciliation (statement made, nothing received yet)
	new({"doctype": "Lender Payout Statement", "statement_number": "BAJAJHF-PO-OCT26", "lender": "BAJAJHF", "statement_date": T.last_end,
	     "period_from": T.last_start, "period_to": T.last_end, "total_lender_commission": 0, "reconciliation_status": "Closed"})
	new({"doctype": "Lender Payout Statement", "statement_number": "ICICI-ADJ-SEP26", "lender": "ICICI",
	     "statement_date": add_days(T.last_start, -1), "period_from": get_first_day(add_days(T.last_start, -1)),
	     "period_to": add_days(T.last_start, -1), "total_lender_commission": 1500, "reconciliation_status": "Disputed",
	     "actual_received_amount": 0})

	# franchise settlements: drafted ones moved on, plus earlier periods for the other statuses
	for fr, status, extra in (("NSK", "Approved", {"deductions": 500}),
	                          ("NGP", "Paid", {"settlement_date": T.today, "payment_reference": "NEFT-SAMPLE-NGP-11"})):
		name = frappe.db.get_value("Franchise Settlement", {"franchise": fr, "settlement_period_from": T.month_start})
		if name:
			doc = frappe.get_doc("Franchise Settlement", name)
			doc.update(dict(extra, settlement_status=status))
			doc.save()
	for number, fr, start, end, status, extra in (
		("NSK-SET-2026-10", "NSK", T.last_start, T.last_end, "Partially Paid", {"payment_reference": "NEFT-SAMPLE-NSK-10"}),
		("NGP-SET-2026-10", "NGP", T.last_start, T.last_end, "Pending Approval", {}),
		("NSK-SET-2026-09", "NSK", T.prev_start, T.prev_end, "Cancelled", {}),
		("NGP-SET-2026-09", "NGP", T.prev_start, T.prev_end, "Draft", {})):
		new(dict({"doctype": "Franchise Settlement", "settlement_number": number, "franchise": fr, "company": company,
		          "settlement_period_from": start, "settlement_period_to": end, "settlement_status": status}, **extra))

	# clawbacks (each drafts a Credit Note automatically)
	sbi_calc = frappe.get_all("Commission Calculation", {"loan_application": A["Disbursed (franchise owned)"]}, pluck="name")[0]
	lic_calcs = frappe.get_all("Commission Calculation", {"loan_application": A["Disbursed (two tranches)"]}, pluck="name", order_by="creation")
	hdfc_calc = frappe.get_all("Commission Calculation", {"loan_application": A["Disbursed (short payout)"]}, pluck="name")[0]

	def inv_of(app):
		si = frappe.db.get_value("Loan Application", app, "sales_invoice")
		return frappe.db.get_value("Commission Invoice", {"erpnext_sales_invoice": si}) if si else None

	for calc, app, reason, pct, recovered, status in (
		(sbi_calc, A["Disbursed (franchise owned)"], "Lender Reversal", 25, 1000, None),
		(lic_calcs[0], A["Disbursed (two tranches)"], "Early Default", 20, 0, "Disputed"),
		(lic_calcs[1], A["Disbursed (two tranches)"], "Other", 5, 0, None),
		(hdfc_calc, A["Disbursed (short payout)"], "Duplicate Payment", 10, 0, "Waived")):
		values = {"doctype": "Commission Clawback", "commission_calculation": calc, "commission_invoice": inv_of(app),
		          "clawback_reason": reason, "clawback_percentage": pct, "recovery_amount": recovered}
		if status:
			values["recovery_status"] = status
		new(values)

	# the foreclosed loan: closing inside the window claws back 100% automatically; record that it was recovered
	app = frappe.get_doc("Loan Application", A["Closed"])
	app.final_status = "Closed"
	app.save()
	for cb in frappe.get_all("Commission Clawback", {"loan_application": A["Closed"]}, pluck="name"):
		d = frappe.get_doc("Commission Clawback", cb)
		d.update({"recovery_amount": d.clawback_amount, "recovery_date": T.today})
		d.save()

	# manual commission invoices for the remaining statuses
	def cinv(lender, number, kind, status, amount, igst=False):
		return new({"doctype": "Commission Invoice", "company": company, "lender": lender, "invoice_type": kind,
		            "invoice_number": number, "due_date": add_days(T.today, 30), "invoice_status": status, "taxable_amount": amount,
		            "igst_amount": round(amount * 0.18, 2) if igst else 0, "cgst_amount": 0 if igst else round(amount * 0.09, 2),
		            "sgst_amount": 0 if igst else round(amount * 0.09, 2), "tds_expected": round(amount * 0.02, 2)}).name
	cinv("ICICI", "DSA/26-27/ADJ-01", "Adjustment", "Pending Approval", 1500, igst=True)
	cinv("BAJAJHF", "DSA/26-27/ADJ-02", "Adjustment", "Cancelled", 2000)
	lic_ci = inv_of(A["Disbursed (two tranches)"])
	if lic_ci:
		frappe.db.set_value("Commission Invoice", lic_ci, "invoice_status", "Paid")
	hdfc_ci = inv_of(A["Disbursed (short payout)"])
	if hdfc_ci:
		frappe.db.set_value("Commission Invoice", hdfc_ci, "invoice_status", "Partially Paid")


def summary(A):
	print("\n=== Applications")
	for case, name in A.items():
		a = frappe.db.get_value("Loan Application", name, ["final_status", "business_channel", "lender", "customer_name",
		                        "invoice_status", "sales_invoice"], as_dict=True)
		print(f"  {name}  {case:<28} {a.final_status:<20} {a.business_channel:<18} {a.lender:<8} {a.customer_name:<18} "
		      f"{a.invoice_status or '':<14} {a.sales_invoice or ''}")
	for dt, field in (("Loan Lead", "lead_status"), ("Loan Customer", "kyc_status"), ("Loan Disbursement", "disbursement_status"),
	                  ("Commission Calculation", "calculation_status"), ("Commission Invoice", "invoice_status"),
	                  ("Commission Invoice", "invoice_type"), ("Lender Payout Statement", "reconciliation_status"),
	                  ("Commission Clawback", "recovery_status"), ("Franchise Settlement", "settlement_status"),
	                  ("Document Checklist Item", "document_status")):
		rows = frappe.db.sql(f"select `{field}`, count(*) from `tab{dt}` group by `{field}` order by 2 desc")
		print(f"=== {dt} by {field}: " + ", ".join(f"{s or '-'} {n}" for s, n in rows))
	print("=== Sales Invoices:", frappe.get_all("Sales Invoice", fields=["name", "customer", "grand_total", "docstatus"]))
	errs = frappe.get_all("Error Log", {"creation": (">=", T.started)}, ["method"], limit=10)
	print("=== Automation errors logged during this run:", errs or "none")


def run():
	global SAMPLE_FILE
	T.today = nowdate()
	T.started = now_datetime()
	T.month_start = get_first_day(T.today)
	T.last_start, T.last_end = get_first_day(add_months(T.today, -1)), get_last_day(add_months(T.today, -1))
	T.prev_start, T.prev_end = get_first_day(add_months(T.today, -2)), get_last_day(add_months(T.today, -2))
	if frappe.db.count("Loan Application") or frappe.db.count("Loan Lead"):
		raise Exception("Loan data already exists on this site; run wipe_loan_data.py first.")

	try:
		from frappe.utils.pdf import get_pdf
		pdf = get_pdf("<h1>SAMPLE DOCUMENT</h1><p>Test data for the DSA loan flow. Not a real document.</p>")
	except Exception:
		from io import BytesIO
		from pypdf import PdfWriter
		w, buf = PdfWriter(), BytesIO()
		w.add_blank_page(width=300, height=120)
		w.write(buf)
		pdf = buf.getvalue()
	existing = frappe.db.get_value("File", {"file_name": "sample_loan_document.pdf", "is_private": 1}, "file_url")
	SAMPLE_FILE = existing or frappe.get_doc({"doctype": "File", "file_name": "sample_loan_document.pdf", "is_private": 1,
	                                          "content": pdf}).insert().file_url

	A = cases()
	money(A)
	# no mail leaves this run: drop anything queued while it ran
	queued = frappe.get_all("Email Queue", {"creation": (">=", T.started)}, pluck="name")
	for q in queued:
		frappe.delete_doc("Email Queue", q, force=True, ignore_permissions=True)
	say(f"Email Queue entries removed (not sent): {len(queued)}")
	summary(A)


frappe.init(site=sys.argv[1] if len(sys.argv) > 1 else "dsaloan.localhost", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
frappe.flags.mute_emails = True
frappe.flags.in_test = False
try:
	run()
	frappe.db.commit()
	print("\ncommitted")
except Exception:
	frappe.db.rollback()
	print("\nROLLED BACK - nothing saved")
	raise
finally:
	frappe.flags.mute_emails = False
	frappe.destroy()
