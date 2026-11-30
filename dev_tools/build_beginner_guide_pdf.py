"""PDF 4 - the DSA Loan Portal explained from zero: the business, Frappe basics, how the DocTypes were made,
the full workflow, the automation, the commission maths, roles, and every change made.

Usage (Windows, from the bench folder):  py apps/dsa_loan/dev_tools/build_beginner_guide_pdf.py . apps/dsa_loan/docs/DSA_Loan_4_Complete_Guide_From_Zero.pdf
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import CondPageBreak, Flowable, KeepTogether, PageBreak, Preformatted, SimpleDocTemplate, Spacer  # noqa: E402

from pdfkit_common import (AMBER, AUTO_BG, GRID, MUTED, NAVY, S, TEAL, WARN_BG, E, P, box, bullets, data_fields,  # noqa: E402
                           load_doctypes, table)

BENCH, OUT = sys.argv[1], sys.argv[2]
MOD = os.path.join(BENCH, "apps", "dsa_loan", "dsa_loan", "dsa_loan_portal")
DOCS = load_doctypes(MOD)
W = A4[0] - 28 * mm
TITLE = "Complete Guide From Zero"


# ---------------------------------------------------------------- small helpers

def footer(c, d):
	w, h = d.pagesize
	c.saveState()
	c.setFont("UI", 7.5)
	c.setFillColor(MUTED)
	c.drawString(14 * mm, 8 * mm, f"DSA Loan Portal  |  {TITLE}  |  Frappe / ERPNext v15")
	c.drawRightString(w - 14 * mm, 8 * mm, f"Page {d.page}")
	c.setStrokeColor(TEAL)
	c.setLineWidth(1.2)
	c.line(14 * mm, h - 10 * mm, w - 14 * mm, h - 10 * mm)
	c.restoreState()


def h1(text):
	return [CondPageBreak(60 * mm), P(text, "h1")]


def h2(text):
	return [CondPageBreak(30 * mm), P(text, "h2")]


def note(text, warn=False):
	return box([P(text)], bg=WARN_BG if warn else AUTO_BG, border=AMBER if warn else TEAL, width=W)


def code(text):
	return box([Preformatted(text.strip("\n"), S["code"])], bg=colors.HexColor("#f6f8fa"), border=GRID, width=W)


def auto(text):
	return f'<font color="#0f7c74"><b>AUTOMATIC:</b></font> {text}'


def tbl(rows, widths):
	return table(rows, [W * w for w in widths])


class FlowChart(Flowable):
	"""Numbered boxes, left to right, wrapping into rows; arrows between them."""

	def __init__(self, steps, cols=4, box_h=17 * mm, gap_x=7 * mm, gap_y=9 * mm, colour=NAVY, auto_steps=()):
		super().__init__()
		self.steps, self.cols, self.box_h, self.gap_x, self.gap_y = steps, cols, box_h, gap_x, gap_y
		self.colour, self.auto_steps = colour, set(auto_steps)
		self.rows = (len(steps) + cols - 1) // cols
		self.box_w = (W - gap_x * (cols - 1)) / cols

	def wrap(self, *args):
		return W, self.rows * self.box_h + (self.rows - 1) * self.gap_y

	def pos(self, i):
		r, c = divmod(i, self.cols)
		x = c * (self.box_w + self.gap_x)
		y = (self.rows - 1 - r) * (self.box_h + self.gap_y)
		return x, y

	def draw(self):
		cv = self.canv
		for i, (title, sub) in enumerate(self.steps):
			x, y = self.pos(i)
			is_auto = i in self.auto_steps
			cv.setFillColor(AUTO_BG if is_auto else colors.HexColor("#eef3f9"))
			cv.setStrokeColor(TEAL if is_auto else self.colour)
			cv.setLineWidth(0.9)
			cv.roundRect(x, y, self.box_w, self.box_h, 2.5 * mm, fill=1, stroke=1)
			cv.setFillColor(TEAL if is_auto else self.colour)
			cv.setFont("UI-B", 8.2)
			cv.drawCentredString(x + self.box_w / 2, y + self.box_h - 5.2 * mm, f"{i + 1}. {title}")
			cv.setFillColor(colors.HexColor("#33475b"))
			cv.setFont("UI", 6.8)
			for j, line in enumerate(sub.split("\n")[:3]):
				cv.drawCentredString(x + self.box_w / 2, y + self.box_h - 9.4 * mm - j * 3.0 * mm, line)
			if i + 1 < len(self.steps):
				nx, ny = self.pos(i + 1)
				cv.setStrokeColor(MUTED)
				cv.setFillColor(MUTED)
				if ny == y:  # same row: arrow right
					ax, ay = x + self.box_w + 0.8 * mm, y + self.box_h / 2
					bx = nx - 0.8 * mm
					cv.line(ax, ay, bx, ay)
					self.head(bx, ay, "right")
				else:  # next row: down from this box, across, down into the next
					sx, sy = x + self.box_w / 2, y - 0.5 * mm
					my = y - self.gap_y / 2
					tx, ty = nx + self.box_w / 2, ny + self.box_h + 0.8 * mm
					p = cv.beginPath()
					p.moveTo(sx, sy)
					p.lineTo(sx, my)
					p.lineTo(tx, my)
					p.lineTo(tx, ty)
					cv.drawPath(p, stroke=1, fill=0)
					self.head(tx, ty, "down")

	def head(self, x, y, way):
		cv = self.canv
		p = cv.beginPath()
		if way == "right":
			p.moveTo(x, y)
			p.lineTo(x - 2 * mm, y + 1.2 * mm)
			p.lineTo(x - 2 * mm, y - 1.2 * mm)
		else:
			p.moveTo(x, y)
			p.lineTo(x - 1.2 * mm, y + 2 * mm)
			p.lineTo(x + 1.2 * mm, y + 2 * mm)
		p.close()
		cv.drawPath(p, stroke=0, fill=1)


# ---------------------------------------------------------------- content

def cover():
	out = [Spacer(1, 28 * mm), P("DSA Loan Portal", "title"), Spacer(1, 3),
	       P("The complete guide, explained from zero", "sub"), Spacer(1, 9 * mm),
	       P("This document explains, in plain words, what the DSA Loan Portal is, how it was built in Frappe, how a "
	         "loan moves from the first phone call to the commission in the bank, what the system does by itself, and "
	         "every change that was made along the way. No prior knowledge of Frappe, loans or programming is needed."),
	       Spacer(1, 6 * mm), P("What is inside", "h2")]
	parts = [
		("1", "The business in simple words", "What a DSA is, who the people are, the words you will hear"),
		("2", "Frappe in simple words", "What a DocType, a record, a field and a link are"),
		("3", "How the DocTypes were created", "The generator script, controllers, migrate and patches"),
		("4", "The 20 DocTypes", "Every screen, what it holds and how records are numbered"),
		("5", "The workflow, step by step", "From lead to closed loan, with every rule the system checks"),
		("6", "How the commission is calculated", "The formula, worked examples, franchise share, clawback"),
		("7", "The automation", "Everything the system does by itself, and the two lender emails"),
		("8", "Roles and access", "The 9 roles, who sees what, and how a person logs in"),
		("9", "Every change that was made", "The full development log, in plain words"),
		("10", "Data, tests and Git", "Master data, the 94-check test, and how the code was pushed"),
	]
	out.append(tbl([["Part", "Title", "What you learn"]] + [[a, f"<b>{b}</b>", c] for a, b, c in parts], [0.08, 0.37, 0.55]))
	out += [Spacer(1, 8 * mm), note("<b>How to read this guide.</b> Green boxes and the word "
	                                f'{auto("")} mark things the system does by itself. Orange boxes are warnings or '
	                                "rules that stop you. Everything else is something a person does on a screen.")]
	return out


def part1():
	out = h1("Part 1 - The business in simple words")
	out += [P("<b>What is a DSA?</b> A <b>DSA (Direct Selling Agent)</b> is a company that finds people who want a "
	          "loan and brings them to a bank. The DSA does not lend money itself. It collects the customer's details "
	          "and documents, sends the file to a bank, follows it until the bank pays out the loan, and then the bank "
	          "pays the DSA a <b>commission</b> - a small percentage of the loan amount. That commission is how the "
	          "DSA earns money."),
	        Spacer(1, 4),
	        P("<b>Example.</b> Priya wants a home loan of Rs 25,00,000. The DSA's agent meets her, collects her PAN, "
	          "Aadhaar, salary slips and bank statements, and sends her file to SBI. SBI approves (sanctions) the loan "
	          "and pays (disburses) Rs 25,00,000 to the builder. SBI then owes the DSA 0.35% of it: Rs 8,750, plus "
	          "GST. The DSA sends SBI an invoice for that money.")]
	out += h2("The people and companies involved")
	out.append(tbl([
		["Who", "What they do"],
		["<b>Customer</b>", "The person who wants the loan (and any co-applicant, e.g. a spouse who earns too)."],
		["<b>DSA</b>", "Our company. Runs branches, agents and the whole process; earns the commission."],
		["<b>Franchise</b>", "A partner business that runs DSA branches in another city and gets a share of the commission."],
		["<b>Lender</b>", "The bank or housing finance company that gives the loan: SBI, HDFC, ICICI, LIC HFL, Bajaj HF."],
		["<b>Agent</b>", "The DSA or franchise employee who meets customers and fills in the forms."],
		["<b>Branch Manager</b>", "Runs one branch and its agents; sends files to the lender."],
		["<b>Accounts</b>", "Checks commissions, invoices the lender and matches the money that comes in."],
	], [0.22, 0.78]))
	out += h2("The three business channels (who owns the branch)")
	out.append(P("Every loan application says which kind of branch it came from. This decides who gets the commission:"))
	out.append(tbl([
		["Business channel", "Meaning", "Franchise gets", "DSA keeps"],
		["<b>DSA Owned</b>", "Our own branch, our own staff.", "0%", "100%"],
		["<b>Franchise Operated</b>", "The DSA owns the business, a franchise runs the branch day to day.", "30%", "70%"],
		["<b>Franchise Owned</b>", "The franchise owns the branch; the DSA provides the lender tie-ups.", "60%", "40%"],
	], [0.22, 0.48, 0.15, 0.15]))
	out += h2("Words you will hear")
	out.append(tbl([
		["Word", "Plain meaning"],
		["Lead", "Someone who might want a loan. Not yet a customer."],
		["KYC", "\"Know Your Customer\" - checking identity with PAN and Aadhaar."],
		["CIBIL score", "A credit score from 300 to 900. Banks like 750+. The report should be less than 30 days old."],
		["Sanction", "The bank says YES and fixes the amount, rate and tenure."],
		["Disbursement", "The bank actually pays out the money. A loan can be paid in parts (tranches)."],
		["Tranche", "One part-payment of a loan, e.g. Rs 20 lakh now and Rs 10 lakh when the building is finished."],
		["LTV (Loan to Value)", "Loan amount as a % of the property's value. RBI caps it: 90% up to Rs 30 lakh, 80% up to Rs 75 lakh, 75% above."],
		["Commission slab", "The rule that says what % the lender pays the DSA for a product."],
		["GST", "Tax the DSA adds on top of its commission (18%). The lender pays it."],
		["TDS", "Tax the lender deducts from what it pays (for example 2%). The DSA gets it back from the tax department later."],
		["Payout statement", "The lender's monthly statement of the commission it actually paid."],
		["Clawback", "If a loan is closed very early, the lender takes back part of the commission."],
		["Settlement", "Paying a franchise its share of the commission."],
	], [0.22, 0.78]))
	return out


def part2():
	out = h1("Part 2 - Frappe in simple words")
	out += [P("<b>Frappe</b> is a free framework for building business software that runs in a web browser. "
	          "<b>ERPNext</b> is an accounting and business app built on Frappe; we use it for the company, "
	          "employees, customers and Sales Invoices. Our own app is called <b>dsa_loan</b>, and it sits next to "
	          "ERPNext on the same site (<font face=\"Courier\">dsaloan.localhost:8001</font>)."),
	        Spacer(1, 4)]
	out.append(tbl([
		["Frappe word", "Think of it as", "Example in our app"],
		["<b>DocType</b>", "A kind of form, and the table that stores it. Like a blank paper form.", "Loan Application"],
		["<b>Record</b> (document)", "One filled-in copy of the form.", "LAPP-2026-00005 for Priya"],
		["<b>Field</b>", "One box on the form.", "Requested Loan Amount"],
		["<b>Link field</b>", "A box that points to a record of another DocType - like writing a reference number.", "Lender = SBI"],
		["<b>Fetch</b>", "A box that copies a value from the linked record by itself.", "Customer Name fetched from the Loan Customer"],
		["<b>Child table</b>", "A small table inside a form, with rows.", "Co-Applicants, checklist rows"],
		["<b>Controller</b>", "Python code that runs when a record is saved: checks rules, calculates numbers.", "loan_application.py"],
		["<b>Form script</b>", "JavaScript that runs in the browser: buttons, auto-fill, filters.", "loan_application.js"],
		["<b>Hook</b>", "A line in hooks.py saying \"when X happens, also run Y\".", "Monthly payout statements"],
		["<b>Role</b>", "A job title that decides what screens a user may open.", "DSA Agent"],
		["<b>User Permission</b>", "Limits a user to certain records, e.g. only their branch.", "DSA Branch = PUN-HO"],
		["<b>Migrate</b>", "The command that updates the database to match the code.", "bench --site dsaloan.localhost migrate"],
		["<b>Patch</b>", "A one-time script run by migrate to fix old data after a change.", "remove_extracted_data_doctypes"],
		["<b>Bench</b>", "The folder and command-line tool that runs Frappe sites.", "~/frappe/frappe-bench-v15"],
	], [0.2, 0.5, 0.3]))
	out += h2("Where things live")
	out.append(code("""
~/frappe/frappe-bench-v15/                  the bench (runs in Ubuntu / WSL)
  apps/frappe, apps/erpnext                 the framework and ERPNext
  apps/dsa_loan/                            OUR APP (this is the Git repository)
    dsa_loan/hooks.py                       wiring: scheduled jobs, events, install steps
    dsa_loan/patches.txt                    list of one-time data fixes
    dsa_loan/dsa_loan_portal/               the module
      doctype/<name>/<name>.json            each DocType's fields and permissions
      doctype/<name>/<name>.py / .js        its controller and form script
      access.py                             the 9 roles and branch limits
      automation.py                         commission, payouts, settlements, clawbacks
      invoicing.py                          lender Sales Invoice + email
      commission_email.py                   commission statement email with the invoice PDF
      document_data.py, flow.py             document checklists and next-step buttons
    dsa_loan/templates/emails/              the commission statement email design
    dev_tools/generate_doctypes.py          the script that writes every DocType
    scripts/                                test, seed and data loading scripts
    sample_data/                            master data + sample loans as JSON
  sites/dsaloan.localhost/                  the site (database settings, files)
"""))
	return out


def part3():
	out = h1("Part 3 - How the DocTypes were created")
	out += [P("Normally you create a DocType by clicking through Frappe's DocType form, field by field. With 20 "
	          "DocTypes and hundreds of fields, that is slow and easy to get wrong, and every teammate's site would "
	          "drift apart. So the DocTypes were <b>written as code</b>, in one Python file, and generated from it. "
	          "Changing a field means changing one line and running the generator again.")]
	out += h2("Step 1 - Describe every DocType in one file")
	out += [P("<font face=\"Courier\">dev_tools/generate_doctypes.py</font> holds a dictionary <b>D</b> with one entry "
	          "per DocType. Small helpers keep each field to one line: <b>F()</b> is a field, <b>S()</b> a section and "
	          "<b>C()</b> a column. A real (shortened) example:"),
	        code("""
D["Loan Disbursement"] = dict(autoname="format:DISB-{YYYY}-{#####}", fields=[
    F("loan_application", "Link", "Loan Application", reqd=1, lst=1),
    F("disbursement_number", "Int", ro=1, lst=1),          # 1, 2, 3 ... filled by code
    F("disbursement_date", "Date", reqd=1),
    F("disbursement_status", "Select", ["Pending", "Confirmed", "Reversed"], reqd=1),
    F("current_disbursement_amount", "Currency", reqd=1),
    F("beneficiary_account_reference", "Data", permlevel=1),   # private: only some roles see it
])
"""),
	        P("<b>F(name, type, options, ...)</b> options: <b>reqd=1</b> required, <b>ro=1</b> read-only, "
	          "<b>lst=1</b> shown in the list, <b>fetch=</b> copy from a link, <b>depends=</b> show only when, "
	          "<b>permlevel=1</b> a private field. <b>autoname</b> decides the record number, e.g. "
	          "DISB-2026-00006.")]
	out += h2("Step 2 - Describe who may do what")
	out += [P("In the same file, an <b>ACCESS</b> table lists, for every DocType, each role's rights: "
	          "<b>r</b> read, <b>w</b> write, <b>c</b> create, <b>d</b> delete, at level 0 (normal fields) and level 1 "
	          "(private fields such as PAN, CIBIL and bank account)."),
	        code("""
LOAN_WORK = {ADMIN: "rwcd", OPS: "rwcd", BM: "rwcd", AGENT: "rwc", FP: "rwc", FBM: "rwcd", FAG: "rwc"}
ACCESS["Loan Application"] = ({**LOAN_WORK, VER: "r", ACC: "r"}, {})
""")]
	out += h2("Step 3 - Generate the files")
	out += [P("Running the generator writes, for every DocType, a folder with its <b>.json</b> (fields + "
	          "permissions + numbering) and a starter <b>.py</b>:"),
	        code("python3 tools/generate_doctypes.py apps/dsa_loan/dsa_loan/dsa_loan_portal \"DSA Loan Portal\""),
	        P("The rule-checking code (controllers) is written by hand in separate files and copied into each DocType "
	          "folder, so regenerating never wipes it out.")]
	out += h2("Step 4 - Migrate")
	out += [P("<b>bench migrate</b> reads the JSON files and creates or changes the database tables. It also runs "
	          "every new <b>patch</b> and the install steps (roles, email templates, the ERPNext service item)."),
	        code("bench --site dsaloan.localhost migrate")]
	out += h2("Step 5 - Patches for sites that already have data")
	out += [P("When something is removed or renamed, old sites still have the old data. A <b>patch</b> is a small "
	          "script listed in <font face=\"Courier\">patches.txt</font> that runs once on each site during migrate. "
	          "The patches written in this project:")]
	out.append(tbl([
		["Patch", "What it does on an existing site"],
		["remove_legacy_doctypes", "Deletes DocTypes from the very first version that are no longer used."],
		["mask_aadhaar_and_backfill_branch", "Keeps only the last 4 Aadhaar digits; gives old records a branch."],
		["sync_naming_counters", "Makes each DocType number on from its highest existing number."],
		["link_commissions_to_payouts", "Connects old commissions to the payout statements that covered them."],
		["remove_logins_rules_and_primary_customer", "Removes Lender Login and Lender Document Rule; moves Primary Customer into Loan Customer."],
		["link_leads_customers_applications", "Links existing leads, customers and applications to each other."],
		["five_loan_types_and_purposes", "Maps old loan types and purposes onto the 5 new loan types."],
		["remove_extracted_data_doctypes", "Deletes the 7 document-data DocTypes (Aadhaar / PAN / ... Data) and their tables."],
		["commission_statement_invoice_line", "Adds the \"invoice attached\" line to the commission email template."],
	], [0.38, 0.62]))
	out += [CondPageBreak(14 * mm), P("Step 6 - Test", "h2")]
	out.append(P("<font face=\"Courier\">scripts/e2e_flow_test.py</font> walks one loan through the whole process "
	             "on the real site, checks 94 things, and then rolls everything back so no test data is left. It "
	             "was run after every change. See Part 10."))
	return out


GROUPS = [
	("Lender masters (set up once by the Admin)", [
		("Lender Type", "Kind of lender: Public Sector Bank, Private Sector Bank, Housing Finance Company, NBFC."),
		("Lender", "A bank or HFC: name, GSTIN, contact, invoice email group, auto-invoice tick."),
		("Lender Branch", "The lender's offices where files are sent (3-4 per lender)."),
		("Loan Product", "What a lender sells: one per loan type (Home Loan, LAP, BT, Plot, Plot + Construction), with rate, min / max amount and tenure."),
		("Loan Scheme", "A special offer inside a product, e.g. salaried home loan, with its own limits and max LTV."),
		("Commission Slab Structure", "How much commission the lender pays for a product: %, GST %, TDS %, basis, dates, clawback rule."),
	]),
	("DSA side", [
		("Franchise", "A franchise partner: owner, city, PAN, status."),
		("DSA Branch", "A branch (our own or a franchise's): manager, Branch Agent, address. Decides who sees which loans."),
	]),
	("Customer and application", [
		("Loan Lead", "A possible customer: name, mobile, loan type, rough amount, source, status."),
		("Loan Customer", "A real customer: identity, KYC, PAN, Aadhaar (masked), CIBIL, income, EMIs."),
		("Co-Applicant", "Child table on the application: other people applying with the customer."),
		("Loan Application", "The loan file: lender, product, amount, property, status, sanction details."),
	]),
	("Documents", [
		("Document Checklist", "One per applicant per application: the list of documents to collect."),
		("Document Checklist Item", "Child table: one row per document - name, file, status."),
	]),
	("Money", [
		("Loan Disbursement", "Each payment the lender makes on a sanctioned loan."),
		("Commission Calculation", "The commission on one disbursement: %, gross, GST, TDS, net."),
		("Commission Invoice", "Our record of an invoice, debit note or credit note to the lender."),
		("Lender Payout Statement", "What the lender actually paid for a month, matched against what we expected."),
		("Commission Clawback", "Commission the lender takes back when a loan closes early."),
		("Franchise Settlement", "A franchise's share of the commission received for a period."),
	]),
]


def numbering(dt):
	a = DOCS[dt].get("autoname") or ""
	if DOCS[dt].get("istable"):
		return "(rows inside a form)"
	if a.startswith("field:"):
		return f"its own code ({a[6:]})"
	return a.replace("format:", "")


def part4():
	out = h1("Part 4 - The 20 DocTypes")
	out.append(P(f"The app has <b>{len(DOCS)} DocTypes</b>. Below, each one in plain words, how its records are "
	             "numbered, and how many fields it has (section and column breaks not counted)."))
	for title, items in GROUPS:
		out += h2(title)
		rows = [["DocType", "What it is", "Record number", "Fields"]]
		for dt, what in items:
			rows.append([f"<b>{dt}</b>", what, numbering(dt), str(len(data_fields(DOCS[dt])))])
		out.append(tbl(rows, [0.22, 0.5, 0.2, 0.08]))
	out += h2("How they connect")
	out.append(code("""
Lender Type --< Lender --< Lender Branch
                Lender --< Loan Product --< Loan Scheme
                Lender --< Commission Slab Structure (per product / scheme)
Franchise  --< DSA Branch

Loan Lead --> Loan Customer --> Loan Application (+ Co-Applicants)
                                  |-- Document Checklist (one per applicant, 13 rows)
                                  |-- Loan Disbursement (1, 2, 3 ...)
                                         |-- Commission Calculation (one per disbursement)
                                                |-- Commission Invoice  (ERPNext Sales Invoice)
                                                |-- Lender Payout Statement (monthly)
                                                |-- Commission Clawback (early closure)
                                                |-- Franchise Settlement (franchise share)
"""))
	out.append(P("<b>--&lt;</b> means \"one to many\": one Lender has many Lender Branches. <b>--&gt;</b> means "
	             "\"becomes / leads to\"."))
	return out


STEPS = [
	("Set up masters", "Admin adds lenders, branches,\nproducts, schemes, slabs"),
	("Loan Lead", "Agent records a possible\ncustomer"),
	("Convert to Customer", "One click copies the lead\ninto a Loan Customer"),
	("KYC + CIBIL", "PAN, Aadhaar, income,\nCIBIL score"),
	("Loan Application", "Lender, product, amount,\nproperty; branch staff auto"),
	("Document Checklist", "Created by itself:\n13 rows per applicant"),
	("Submit to lender", "Lender reference number\nand submission date"),
	("Sanctioned", "Amount, rate, tenure,\nsanction date"),
	("Disbursement", "Each payment, Confirmed;\nstatus moves by itself"),
	("Commission", "Calculated by itself on\neach confirmed payment"),
	("Invoice + emails", "Sales Invoice raised and\nemailed with PDF"),
	("Payout + settlement", "Monthly statement, franchise\nshare, clawback"),
]


def part5():
	out = h1("Part 5 - The workflow, step by step")
	out.append(P("This is the life of one loan. Blue boxes are done by a person; green boxes happen by themselves."))
	out.append(Spacer(1, 4))
	out.append(FlowChart(STEPS, cols=4, auto_steps=(5, 9, 10, 11)))
	out.append(Spacer(1, 6))
	detail = [
		("Step 1 - Set up the masters (DSA Admin, once)",
		 ["Add each <b>Lender Type</b> and <b>Lender</b>, then its <b>Lender Branches</b>.",
		  "Add a <b>Loan Product</b> per loan type and, if needed, <b>Loan Schemes</b> inside it.",
		  "Add a <b>Commission Slab Structure</b> per product: commission %, GST 18%, TDS %, which amount it is "
		  "calculated on, valid-from date, and the clawback rule. Mark it <b>Active</b>.",
		  "Add <b>Franchises</b> and <b>DSA Branches</b>. On each branch set the <b>Branch Manager</b> and the "
		  "<b>Branch Agent</b>.",
		  "Add members to each lender's <b>Invoice Email Group</b> (who receives invoices)."], []),
		("Step 2 - Record the lead (Agent)",
		 ["Open <b>Loan Lead → New</b>: name, mobile, city, loan type, rough amount, where the lead came from.",
		  "Move its status as you talk to them: New → Contacted → Interested → Qualified."], []),
		("Step 3 - Convert to a customer (Agent)",
		 ["Press <b>Convert to Customer</b>. A <b>Loan Customer</b> is created with the lead's details, linked back "
		  "to the lead, and the lead becomes <b>Converted</b>. If the same person was a customer before, that "
		  "record is reused instead of making a duplicate."], []),
		("Step 4 - KYC and credit (Agent)",
		 ["On the customer, fill PAN, Aadhaar, date of birth, employment, income, existing EMIs and CIBIL score with "
		  "its report date. Set <b>KYC Status</b> to Verified once checked."],
		 ["Only the last 4 digits of Aadhaar are kept.",
		  "PAN, Aadhaar, CIBIL and income are private fields: DSA Accounts cannot see them."]),
		("Step 5 - Create the loan application (Agent)",
		 ["From the customer, press <b>New Loan Application</b>: the customer and lead are filled in.",
		  "Choose the <b>Business Channel</b>, the <b>DSA Branch</b> (and Franchise if it is a franchise loan), the "
		  "<b>Lender</b>, <b>Loan Product</b>, <b>Loan Type</b> and <b>Loan Purpose</b>, the amount, tenure and "
		  "property details. Add co-applicants if any."],
		 [auto("the Company is taken from the branch; the Branch Manager and the Assigned Agent are filled from the "
		       "DSA Branch."),
		  "Loan Purpose only offers the purposes of the chosen Loan Type (e.g. Plot → Plot Purchase).",
		  "The branch must match the channel: a DSA-owned loan needs a DSA branch, a franchise loan needs a branch "
		  "of that franchise.",
		  "The amount and tenure must be inside the product's and scheme's minimum and maximum.",
		  "For Home Loan and Balance Transfer, the amount cannot be more than the RBI LTV limit of the property "
		  "value (90% / 80% / 75%), or the scheme's lower limit.",
		  "The customer cannot also be a co-applicant, and nobody can be added twice."]),
		("Step 6 - Collect the documents (Agent, Document Verifier)",
		 [auto("when the application is saved, a <b>Document Checklist</b> is created for the customer and each "
		       "co-applicant, with 13 rows: Aadhaar, PAN, Address Proof, 6-month Bank Statement, 3 Salary Slips, "
		       "3 ITRs and 3 Form 16s. Salary slips and Form 16 are marked Not Applicable for non-salaried people."),
		  "Attach each file to its row - the row becomes <b>Received</b> by itself.",
		  "The verifier checks the file and marks it <b>Verified</b>, or presses <b>Mark Received as Verified</b>."],
		 ["A row cannot be Verified without its file attached."]),
		("Step 7 - Submit to the lender (Branch Manager)",
		 ["Move the Application Status: Documents Pending → Ready for Submission → <b>Submitted</b>. Fill the "
		  "lender's application number and submission date on the form; the button only asks for what is still "
		  "empty."],
		 ["A warning appears if the CIBIL report is missing or older than 30 days."]),
		("Step 8 - Lender decision",
		 ["Under Review → (Query Raised) → <b>Sanctioned</b> with the sanctioned amount, rate, tenure, sanction "
		  "date and validity - or <b>Rejected</b> with a reason, or On Hold / Withdrawn."],
		 ["Sanctioned needs the amount and date; Rejected needs the reason.",
		  "The sanction date cannot be before the submission date."]),
		("Step 9 - Disbursement (Branch Manager / Accounts)",
		 ["Press <b>New Disbursement</b> for each payment: date, amount, payment mode, UTR reference. Set it "
		  "<b>Confirmed</b> when the money has really gone out."],
		 [auto("disbursements are numbered 1, 2, 3 for each loan; the total and balance are worked out; the "
		       "application becomes <b>Partially Disbursed</b>, and <b>Disbursed</b> when nothing is left."),
		  "Only a Sanctioned loan can be disbursed, and never more than the sanctioned amount.",
		  "You cannot type Disbursed by hand - only a confirmed disbursement can do that.",
		  "A confirmed amount is locked. To undo it, mark it <b>Reversed</b> (its commission is reversed too) and "
		  "make a new one."]),
		("Steps 10-12 - Commission, invoice, payout (automatic + Accounts)",
		 ["Everything from here is explained in Part 6 (the maths) and Part 7 (the automation). In short: the "
		  "commission is calculated on each confirmed disbursement; when the loan is fully disbursed a Sales "
		  "Invoice is raised and emailed to the lender with its PDF; every month the payout statement is made; "
		  "Accounts matches what the lender paid; franchise settlements, debit notes and clawbacks follow."], []),
		("Step 13 - Closing the loan",
		 ["When the customer repays fully or moves the loan, set the status to <b>Closed</b>."],
		 [auto("if it closes inside the slab's clawback window, a Commission Clawback and a Credit Note are made.")]),
	]
	for title, todo, rules in detail:
		block = [P(title, "h3")] + bullets(todo)
		if rules:
			block.append(Spacer(1, 2))
			block.append(box(bullets(rules), bg=WARN_BG, border=AMBER, width=W - 4))
		block.append(Spacer(1, 4))
		out.append(KeepTogether(block))
	out += h2("All the Application Status values")
	out.append(tbl([
		["Status", "Meaning", "Set by"],
		["Draft", "Just created.", "System"],
		["Documents Pending", "Waiting for documents.", "Agent"],
		["Ready for Submission", "All documents in.", "Agent / Branch Manager"],
		["Submitted", "Sent to the lender.", "Branch Manager"],
		["Under Review / Query Raised", "Lender is checking / has a question.", "Branch Manager"],
		["Sanctioned / Rejected / On Hold / Withdrawn", "Lender's decision, or the customer drops out.", "Branch Manager"],
		["Partially Disbursed / Disbursed", "Part / all of the money paid out.", "System (from disbursements)"],
		["Closed", "Loan repaid or moved.", "Branch Manager / Admin"],
	], [0.34, 0.4, 0.26]))
	return out


def part6():
	out = h1("Part 6 - How the commission is calculated")
	out += h2("1. Which slab is used")
	out.append(P("When a disbursement is confirmed, the system looks for an <b>Active</b> Commission Slab Structure "
	             "of that lender that is valid on the disbursement date, in this order, and takes the first it finds:"))
	out += bullets(["a slab for the exact <b>product + scheme</b> of the loan,",
	                "else a slab for the <b>product</b> (no scheme),",
	                "else a <b>lender-wide</b> slab (no product, no scheme)."])
	out.append(P("If no slab is found, a message says so and Accounts creates the calculation by hand."))
	out += h2("2. The formula")
	out.append(code("""
basis amount  = the disbursed amount        (or the sanctioned amount, if the slab says "Sanctioned Amount")
gross         = basis amount x commission %   (or the fixed amount, if the slab pays a fixed amount)
GST           = gross x GST %               (added - the lender pays it)
TDS           = gross x TDS %               (deducted by the lender)
net           = gross + GST - TDS - other deductions
"""))
	out.append(P("The %, GST % and TDS % are copied from the slab when the calculation is made, so changing a slab "
	             "later never changes old commissions."))
	out += h2("3. Worked example - Priya, SBI Home Loan, DSA Owned")
	out.append(tbl([
		["Item", "Working", "Amount"],
		["Disbursed (basis)", "one payment", "Rs 25,00,000"],
		["Gross commission", "25,00,000 x 0.35%", "<b>Rs 8,750</b>"],
		["GST 18%", "8,750 x 18%", "+ Rs 1,575"],
		["TDS 2%", "8,750 x 2%", "- Rs 175"],
		["Net commission", "8,750 + 1,575 - 175", "<b>Rs 10,150</b>"],
		["Franchise share", "DSA Owned = 0%", "Rs 0 - the DSA keeps all of it"],
	], [0.3, 0.42, 0.28]))
	out += h2("4. Worked example - two tranches, Franchise Operated")
	out.append(P("Sneha's HDFC home loan of Rs 30,00,000 was paid in two parts. Each confirmed payment gets its own "
	             "commission (HDFC home loan slab 0.45%):"))
	out.append(tbl([
		["Disbursement", "Amount", "Gross commission (0.45%)"],
		["1", "Rs 20,00,000", "Rs 9,000"],
		["2", "Rs 10,00,000", "Rs 4,500"],
		["Total", "Rs 30,00,000", "<b>Rs 13,500</b>"],
	], [0.3, 0.35, 0.35]))
	out.append(P("The branch is run by the franchise (Franchise Operated = 30%), so once HDFC has <b>paid</b>, the "
	             "franchise's settlement is 30% of Rs 13,500 = <b>Rs 4,050</b> and the DSA keeps Rs 9,450. The share is "
	             "always worked out on the gross commission, and only for commission the lender has actually paid "
	             "(Paid or Partially Paid)."))
	out += h2("5. Commission status, from start to end")
	out.append(tbl([
		["Status", "When"],
		["Calculated", "Made on a confirmed disbursement."],
		["Approved", "Accounts has checked it (optional)."],
		["Invoiced", "The lender's Sales Invoice has been raised for it."],
		["Partially Paid / Paid", "The lender's payout statement was Partially Matched / Matched."],
		["Reversed", "Its disbursement was reversed before the commission was invoiced."],
	], [0.3, 0.7]))
	out += h2("6. When the lender pays less - Debit Note")
	out.append(P("Accounts enters what the lender actually paid on the <b>Lender Payout Statement</b>. If it is "
	             "<b>Partially Matched</b> (less than expected), a draft <b>Debit Note</b> is made for the shortfall, "
	             "with CGST 9% + SGST 9% on it, so the DSA can claim the rest."))
	out += h2("7. When a loan closes early - Clawback")
	out.append(P("Each slab has a clawback rule; the sample slabs say \"if the loan closes within 6 months, take back "
	             "100%\". When an "
	             "application is set to <b>Closed</b> within that window (counted from the disbursement date), a "
	             "<b>Commission Clawback</b> is made for each commission on the loan, and a draft <b>Credit Note</b> "
	             "for the amount taken back."))
	return out


def part7():
	out = h1("Part 7 - The automation")
	out.append(P("\"Automation\" means work the system does by itself when something happens. Here is all of it:"))
	out.append(tbl([
		["When this happens", "The system does this by itself", "Code"],
		["A lead is converted", "Creates / reuses the Loan Customer and links lead ↔ customer; lead becomes Converted.", "loan_lead.py"],
		["A DSA Branch is picked on an application", "Fills Company, Branch Manager and Assigned Agent from the branch.", "loan_application.py / .js"],
		["An application is saved", "Creates a Document Checklist (13 rows) for each applicant; gives customers the branch.", "document_data.py"],
		["A file is attached to a checklist row", "Row becomes Received.", "document_checklist.js"],
		["A disbursement is Confirmed", "Numbers it, updates totals and balance, moves the status, makes the Commission Calculation.", "loan_disbursement.py, automation.py"],
		["The loan becomes Disbursed", "Raises and submits the ERPNext Sales Invoice to the lender (one line per commission, due in 30 days).", "invoicing.py"],
		["The Sales Invoice is raised", "Makes the Commission Invoice; commissions become Invoiced; sends both emails (below).", "automation.py, commission_email.py"],
		["1st of every month", "Makes a Lender Payout Statement per lender for last month's commissions, with the expected amount.", "hooks.py (scheduler)"],
		["A payout statement is Matched / Partially Matched", "Commissions become Paid / Partially Paid; Franchise Settlement drafts; Debit Note if short.", "automation.py"],
		["A loan is Closed early", "Commission Clawback + Credit Note.", "automation.py"],
		["A new branch is added to a franchise", "Its franchise users get access to it.", "access.py"],
	], [0.27, 0.5, 0.23]))
	out.append(Spacer(1, 4))
	out.append(note("<b>Safety rule.</b> Every automatic step runs inside its own \"savepoint\". If it fails (for "
	                "example, no commission slab), only that step is undone, the error is logged, and a message is "
	                "shown - the person's own save always goes through."))
	out += h2("The two emails to the lender")
	out.append(P("When the Sales Invoice is raised, two emails go to the members of the lender's <b>Invoice Email "
	             "Group</b> (for example \"State Bank of India Invoices\"), from the outgoing email account:"))
	out.append(tbl([
		["Email", "What it says", "Attachment"],
		["<b>DSA Disbursement Invoice</b>", "Loan disbursed, a table of each disbursement and its commission, invoice total and due date.", "Sales Invoice PDF"],
		["<b>DSA Commission Statement</b> (one per commission)", "A formal statement: loan details, commission %, base, gross, GST, TDS, net payable, a request to confirm, and \"our tax invoice ... is attached\".", "Same Sales Invoice PDF"],
	], [0.27, 0.53, 0.2]))
	out += bullets([
		"Both are kept as <b>Communications</b> on the Sales Invoice, linked to the Loan Application, the Lender and "
		"(for the statement) the Commission Calculation - open the invoice's Activity to see them.",
		"Both designs are <b>Email Templates</b> you can edit in Frappe (Email Template list).",
		"If there is no outgoing email account or nobody in the group, the email is saved but not sent, and the "
		"application shows \"Email Pending\".",
		"An empty group never falls back to the bank's public address."])
	out.append(note("Tested on 27 Nov 2026: Priya Joshi (Sample) → LAPP-2026-00005 → DISB-2026-00006 → COMM-2026-00006 "
	                "→ ACC-SINV-2026-00011. Both emails were sent with the PDF attached (only to the developer's own address "
	                "for the test)."))
	return out


def part8():
	out = h1("Part 8 - Roles and access")
	out.append(code("""
1. DSA Admin                          head office: masters, everything
   +-- 2. DSA Operations Manager      runs loan work across every branch
         +-- 3. DSA Accounts          commission, invoices, payouts, settlements
         +-- 4. Document Verifier     checks documents
         +-- 5. DSA Branch Manager    runs one DSA branch
         |     +-- 6. DSA Agent       leads, customers, applications, documents
         +-- 7. Franchise Partner     franchise owner: all their franchise's branches
               +-- 8. Franchise Branch Manager    runs one franchise branch
                     +-- 9. Franchise Agent       same work as a DSA Agent, in a franchise branch
"""))
	out.append(tbl([
		["Screens", "Admin", "Ops", "Accounts", "Verifier", "Branch Mgr", "Agent", "Fr. Partner", "Fr. BM", "Fr. Agent"],
		["Masters (lenders, products, branches...)", "Full", "View", "View", "View", "View", "View", "View", "View", "View"],
		["Commission Slab", "Full", "View", "Full", "-", "View", "-", "-", "-", "-"],
		["Lead / Customer / Application / Checklist", "Full", "Full", "View*", "View / Edit*", "Full", "Add/Edit", "Add/Edit", "Full", "Add/Edit"],
		["Loan Disbursement", "Full", "Full", "Full", "-", "Add/Edit", "View", "View", "Add/Edit", "View"],
		["Commission, Invoice, Payout, Clawback", "View", "View", "Full", "-", "View", "-", "-", "-", "-"],
		["Franchise Settlement", "View", "View", "Full", "-", "View", "-", "View", "View", "-"],
	], [0.22] + [0.0867] * 9))
	out.append(P("* Accounts: no access to Leads and Checklists, view only on Customers and Applications, and never "
	             "sees PAN, Aadhaar, CIBIL or income. Verifier: view on Customers and Applications, edit on Checklists. "
	             "Full = view, add, edit, delete. Agents can never delete. Franchise roles never see the lender's "
	             "commission - only their own settlement.", "small"))
	out += h2("Who sees which records")
	out.append(P("Roles decide <b>which screens</b>. <b>User Permissions</b> decide <b>which records</b>: a user given "
	             "DSA Branch = PUN-HO only sees PUN-HO's leads, customers and loans. Franchise users get their "
	             "Franchise too, and every branch of it. Users with no branch (Admin, Ops, Accounts) see everything. "
	             "DSA roles can only be given DSA branches; franchise roles only their franchise's branches."))
	out += h2("How a person starts using it")
	out += bullets([
		"Administrator: <b>User → New</b>, email and name, untick \"Send Welcome Email\", save.",
		"Tab <b>Roles &amp; Permissions</b>: tick one of the 9 roles. User Type = System User.",
		"<b>Set User Permissions</b>: DSA Branch (and Franchise for franchise staff).",
		"Set a password (Reset Password), then they log in at "
		"<font face=\"Courier\">http://dsaloan.localhost:8001/login</font>.",
		"The site address only works on this computer; for teammates on other laptops the site must be hosted "
		"(Frappe Cloud, a VPS, or the office network)."])
	out.append(note("Do not edit permissions in <b>Role Permissions Manager</b>: it overrides the app's own table. "
	                "That once locked 7 roles out of DSA Branch; \"Restore Original Permissions\" fixes it.", warn=True))
	return out


def part9():
	out = h1("Part 9 - Every change that was made")
	out.append(P("The development, grouped by topic, in the order it happened. Earlier work (before this guide) is "
	             "summarised first."))
	log = [
		("Foundation (20-26 Nov)", [
			"DocTypes rebuilt from 7 specification PDFs into one generator script, then aligned with the DSA Home "
			"Loan Blueprint.",
			"Roles, branch data separation, Aadhaar masking, CIBIL checks.",
			"Lender Sales Invoice raised and emailed automatically on disbursement.",
			"Per-DocType numbering, RBI LTV and limit checks, PIN code checks.",
			"Automation for commission, invoices, payouts, franchise settlements and clawbacks.",
			"Connected forms with next-step buttons; sample data and a loader; admin dashboard."]),
		("Clean-up of fields (from the handwritten list)", [
			"<b>Lender</b>: removed registered company name, lender status, invoice template; ERPNext customer hidden.",
			"<b>Franchise</b>: removed owner employee, registered address, settlement %. <b>DSA Branch</b>: removed branch type.",
			"<b>Co-Applicant</b>: removed applicant type and ownership %; name is fetched.",
			"<b>Loan Product</b>: removed fee and validity fields. <b>Loan Customer</b>: removed status and consent fields.",
			"<b>Loan Application</b>: one Loan Customer link instead of lead + primary customer; company taken from the "
			"branch; new <b>Business Channel</b> (DSA Owned / Franchise Operated 30% / Franchise Owned 60%); old "
			"workflow fields removed; lender invoice section hidden.",
			"<b>Disbursement</b>: number automatic, type removed. <b>Commission Calculation</b>: status, date, "
			"franchise, branch and agent hidden.",
			"All 15 Remarks fields removed.",
			"DocTypes <b>Lender Login</b> and <b>Lender Document Rule</b> deleted."]),
		("Roles", [
			"Finalised 8 roles, then added <b>DSA Operations Manager</b> = 9. The old \"Branch Manager\" role was deleted.",
			"A branch can only be given to roles of the right side (DSA branches to DSA roles, franchise branches to "
			"franchise roles).",
			"A custom permission on DSA Branch that blocked 7 roles was reset so the site matches the access table."]),
		("The loan flow", [
			"Loan Lead: Assignment section removed; <b>Lead → Customer → Application</b> linked, with buttons both ways.",
			"Loan Customer: KYC Status in its own section.",
			"Loan Application: one <b>Application Status</b> field; <b>5 loan types</b> (Home Loan, LAP, Balance "
			"Transfer, Plot, Plot + Construction); purposes depend on the type; Branch Manager and Agent filled from "
			"the DSA Branch (new field <b>Branch Agent</b>).",
			"Sanction and submission details are typed once on the form; the buttons only ask for what is missing."]),
		("Documents", [
			"The OCR / ExtractIQ connection was stopped and removed.",
			"The 7 data DocTypes (Aadhaar, PAN, Address Proof, Bank Statement, Salary Slip, ITR, Form 16 Data) were "
			"deleted. The checklist is now a simple list: name, file, status.",
			"Attaching a file marks a row Received; a row cannot be Verified without a file."]),
		("Data", [
			"All records deleted (after a backup), keeping DocTypes and roles.",
			"New master data: 5 lenders (SBI, HDFC, ICICI, LIC HFL, Bajaj HF) with 3-4 branches each, a product and "
			"a commission slab for all 5 loan types per lender, 2 franchises, 3 DSA branches.",
			"One complete sample loan per business channel; sample emails use @example.com.",
			"Lender email groups hold only the team's own addresses."]),
		("Emails", [
			"Email Template <b>DSA Commission Statement</b> created from the LoanOrbit design.",
			"It is now sent automatically with the Sales Invoice PDF attached; the old Disbursement Invoice email is "
			"kept as well."]),
		("Sharing", [
			"Sample data re-exported for the 20 DocTypes (leaving out the one case with a real person's name); the "
			"loader has a masters-only option.",
			"Everything committed and pushed to GitHub: <b>main</b> and <b>kalyani/loan-application-form</b> "
			"(commit 0ef7298)."]),
	]
	for title, items in log:
		out.append(KeepTogether([P(title, "h3")] + bullets(items) + [Spacer(1, 3)]))
	return out


def part10():
	out = h1("Part 10 - Data, tests and Git")
	out += h2("Run the app")
	out.append(code("""
# open Ubuntu (WSL), then:
cd ~/frappe/frappe-bench-v15
bench start                                   # leave this running
# browser: http://dsaloan.localhost:8001  (user Administrator)
"""))
	out += h2("After pulling new code")
	out.append(code("""
cd ~/frappe/frappe-bench-v15/apps/dsa_loan && git pull upstream main
cd ~/frappe/frappe-bench-v15 && bench --site dsaloan.localhost migrate
"""))
	out += h2("Load the master data into a new site")
	out.append(code("""
cd ~/frappe/frappe-bench-v15/sites
../env/bin/python ../apps/dsa_loan/scripts/load_sample_data.py <site> --masters-only   # masters only
../env/bin/python ../apps/dsa_loan/scripts/load_sample_data.py <site>                  # + 4 sample loans
"""))
	out.append(P("Safe to run twice (existing records are skipped). It sends no emails. Email groups are created "
	             "empty - add your own members. To refresh the files from your site: "
	             "<font face=\"Courier\">../env/bin/python ../apps/dsa_loan/dev_tools/export_sample_data.py dsaloan.localhost</font>."))
	out += h2("The end-to-end test")
	out.append(code("""
cd ~/frappe/frappe-bench-v15/sites
../env/bin/python ../apps/dsa_loan/scripts/e2e_flow_test.py dsaloan.localhost
# -> 94/94 checks passed; all test data rolled back.
"""))
	out.append(P("It builds masters, a lead, customer and co-applicant, a franchise loan (and checks the channel and "
	             "branch rules), checklists, sanction, disbursements, the automatic commission and invoice, payout "
	             "reconciliation, franchise settlement and clawback. It then logs in as real users of different roles "
	             "to check field-level access and branch separation - and finally undoes it all."))
	out += h2("Change a DocType (the developer's loop)")
	out += bullets([
		"Edit <font face=\"Courier\">tools/generate_doctypes.py</font> (fields, permissions) or "
		"<font face=\"Courier\">tools/controllers/*</font> (rules).",
		"Run the generator and copy the controllers into the DocType folders and "
		"<font face=\"Courier\">dev_tools/</font>.",
		"If old data must change, add a patch to <font face=\"Courier\">patches.txt</font>.",
		"<b>bench migrate</b>, run the test, check the screen in the browser."])
	out += h2("Save to GitHub")
	out.append(code("""
cd ~/frappe/frappe-bench-v15/apps/dsa_loan
git status                          # check: no passwords, no real people's data
git add -A
git commit -m "what you changed"
git push upstream kalyani/loan-application-form
git push upstream HEAD:main         # only when the team agrees
"""))
	out.append(note("Never commit files with real passwords or teammates' emails (demo_users.txt, tools/_e.py, "
	                "tools/_add_team_emails.py - these live outside the repository on purpose). Never force-push "
	                "main.", warn=True))
	return out


def main():
	doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=14 * mm,
	                        bottomMargin=14 * mm, title="DSA Loan Portal - Complete Guide From Zero",
	                        author="DSA Loan Portal")
	story = cover() + [PageBreak()]
	for part in (part1, part2, part3, part4, part5, part6, part7, part8, part9, part10):
		story += part() + ([] if part is part9 else [PageBreak()])  # part 10 follows part 9's tail on the same page
	story.pop()
	doc.build(story, onFirstPage=footer, onLaterPages=footer)
	print("wrote", OUT)


if __name__ == "__main__":
	main()
