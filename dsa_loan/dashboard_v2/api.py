"""Read-only APIs for the internal DSA lender operations dashboard."""

from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, nowdate, strip_html_tags

PAGE = "dsa-admin-dashboard-v2"
DEFAULT_PRESET = "this_month"
MAX_ROWS = 5000
PRESETS = [
    {"value": "today", "label": "Today"},
    {"value": "this_week", "label": "This Week"},
    {"value": "this_month", "label": "This Month"},
    {"value": "last_month", "label": "Last Month"},
    {"value": "this_quarter", "label": "This Quarter"},
    {"value": "this_year", "label": "This Year"},
    {"value": "custom", "label": "Custom Range"},
]

DSA_ROLES = {
    "DSA Admin",
    "DSA Operations Manager",
    "Branch Manager",
    "DSA Agent",
    "Document Verifier",
    "DSA Accounts",
    "Franchise Partner",
    "Franchise Manager",
    "Franchise Staff",
}

def _guard():
    """Allow authorized DSA dashboard users and System Managers."""
    if frappe.session.user == "Guest":
        frappe.throw(
            _("Please log in to access the dashboard."),
            frappe.PermissionError,
        )

    user_roles = set(frappe.get_roles())

    allowed_roles = DSA_ROLES | {"System Manager"}

    if not user_roles.intersection(allowed_roles):
        frappe.throw(
            _("You do not have permission to access this dashboard."),
            frappe.PermissionError,
        )

def _has_doctype(doctype):
    return bool(frappe.db.exists("DocType", doctype))


def _fields(doctype):
    return {df.fieldname for df in frappe.get_meta(doctype).fields} | {
        "name", "creation", "modified", "owner", "modified_by", "docstatus"
    }


def _read(doctype, fields, filters=None, order_by=None, limit=MAX_ROWS):
    """Read with Frappe list permissions; return [] for absent optional doctypes."""
    if not _has_doctype(doctype) or not frappe.has_permission(doctype, "read"):
        return []
    available = _fields(doctype)
    selected = [field for field in fields if field in available]
    if "name" not in selected:
        selected.insert(0, "name")
    for condition in filters or []:
        if condition[0] not in available:
            return []
    return frappe.get_list(
        doctype,
        fields=selected,
        filters=filters or None,
        order_by=order_by,
        limit_page_length=limit,
    )


def _count(doctype, filters=None):
    if not _has_doctype(doctype) or not frappe.has_permission(doctype, "read"):
        return 0
    available = _fields(doctype)
    if any(row[0] not in available for row in (filters or [])):
        return 0
    return cint(frappe.db.count(doctype, filters=filters or {}))


def _route(doctype, filters=None):
    return {"doctype": doctype, "filters": filters or {}}


def _period(preset, from_date=None, to_date=None):
    today = getdate(nowdate())
    if preset == "custom":
        if not from_date or not to_date:
            frappe.throw(_("Choose both From and To dates."))
        start, end = getdate(from_date), getdate(to_date)
        if start > end:
            frappe.throw(_("From date must be on or before To date."))
        return start, end
    if preset == "today":
        return today, today
    if preset == "this_week":
        start = today - timedelta(days=today.weekday())
        return start, start + timedelta(days=6)
    if preset == "last_month":
        end = today.replace(day=1) - timedelta(days=1)
        return end.replace(day=1), end
    if preset == "this_quarter":
        month = ((today.month - 1) // 3) * 3 + 1
        start = date(today.year, month, 1)
        next_quarter = (month + 3 - 1) % 12 + 1
        year = today.year + (1 if month > 9 else 0)
        end = date(year, next_quarter, 1) - timedelta(days=1)
        return start, end
    if preset == "this_year":
        return date(today.year, 1, 1), date(today.year, 12, 31)
    if preset == "this_month":
        start = today.replace(day=1)
        if today.month == 12:
            end = date(today.year, 12, 31)
        else:
            end = date(today.year, today.month + 1, 1) - timedelta(days=1)
        return start, end
    frappe.throw(_("Unknown date range."))


def _date_filter(field, start, end):
    return [field, "between", [str(start), str(end)]]


def _lender_filter(lender):
    return [["lender", "=", lender]] if lender else []


def _safe_name(row, field):
    return row.get(field) or ""


@frappe.whitelist()
def get_context():
    _guard()

    user = frappe.get_cached_doc("User", frappe.session.user)
    roles = set(frappe.get_roles())

    def can_read(doctype):
        return (
            _has_doctype(doctype)
            and frappe.has_permission(doctype, "read")
        )

    # Lender filter
    lender_rows = _read(
        "Lender",
        ["lender_name", "lender_status"],
        order_by="lender_name asc",
        limit=1000,
    )

    lender_options = [{"value": "", "label": "All Lenders"}]

    lender_options.extend(
        {
            "value": row.name,
            "label": row.get("lender_name") or row.name,
        }
        for row in lender_rows
    )

    # Navigation grouped by business function
    navigation = [
        {
            "key": "dashboard",
            "label": "Dashboard",
            "icon": "layout-dashboard",
            "items": [
                {
                    "label": "Overview",
                    "route": ["dsa-admin-dashboard-v2"],
                }
            ],
        },
        {
            "key": "customers",
            "label": "Leads & Customers",
            "icon": "users",
            "doctypes": [
                ("Leads", "Loan Lead"),
                ("Customers", "Loan Customer"),
            ],
        },
        {
            "key": "operations",
            "label": "Loan Operations",
            "icon": "briefcase-business",
            "doctypes": [
                ("Applications", "Loan Application"),
                ("Documents", "Document Checklist"),
                ("Disbursements", "Loan Disbursement"),
            ],
        },
        {
            "key": "finance",
            "label": "Finance",
            "icon": "wallet",
            "doctypes": [
                ("Commission Calculations", "Commission Calculation"),
                ("Commission Invoices", "Commission Invoice"),
                ("Commission Clawbacks", "Commission Clawback"),
                ("Lender Payout Statements", "Lender Payout Statement"),
            ],
        },
        {
            "key": "network",
            "label": "Network Management",
            "icon": "network",
            "doctypes": [
                ("Lenders", "Lender"),
                ("Lender Branches", "Lender Branch"),
                ("DSA Branches", "DSA Branch"),
                ("Franchises", "Franchise"),
            ],
        },
    ]

    sidebar = []

    for section in navigation:
        items = list(section.get("items", []))

        for label, doctype in section.get("doctypes", []):
            if can_read(doctype):
                items.append({
                    "label": label,
                    "doctype": doctype,
                    "route": ["List", doctype],
                })

        if items:
            sidebar.append({
                "key": section["key"],
                "label": section["label"],
                "icon": section["icon"],
                "items": items,
            })

    # Quick actions
    quick_action_definitions = [
        ("New Lead", "plus", "Loan Lead"),
        ("New Customer", "user-plus", "Loan Customer"),
        ("New Application", "file-plus", "Loan Application"),
        ("New Disbursement", "wallet", "Loan Disbursement"),
        ("New Lender", "landmark", "Lender"),
    ]

    quick_actions = []

    for label, icon_name, doctype in quick_action_definitions:
        if (
            _has_doctype(doctype)
            and frappe.has_permission(doctype, "create")
        ):
            quick_actions.append({
                "label": label,
                "icon": icon_name,
                "doctype": doctype,
            })

    return {
        "first_name": user.first_name or "",
        "full_name": user.full_name or "",
        "image": user.user_image or "",
        "user": frappe.session.user,
        "page": PAGE,
        "roles": list(roles),
        "is_system_manager": "System Manager" in roles,
        "presets": PRESETS,
        "default_preset": DEFAULT_PRESET,
        "lenders": lender_options,
        "default_lender": "",
        "quick_actions": quick_actions,
        "sidebar": sidebar,
        "currency": "INR",
    }


@frappe.whitelist()
def get_overview(preset=None, lender=None, from_date=None, to_date=None):
    _guard()

    start, end = _period(preset or DEFAULT_PRESET, from_date, to_date)
    date_range = [str(start), str(end)]

    selected_lender = (
        lender
        if lender and frappe.db.exists("Lender", lender)
        else ""
    )

    lender_filters = [["lender", "=", selected_lender]] if selected_lender else []

    # --------------------------------------------------
    # Applications
    # --------------------------------------------------
    applications = _read(
        "Loan Application",
        [
            "name", "lender", "application_date", "application_status",
            "final_status", "manager_approval", "requested_loan_amount",
            "sanctioned_amount", "dsa_branch", "franchise",
            "assigned_agent", "branch_manager",
        ],
        lender_filters + [_date_filter("application_date", start, end)],
        "application_date desc",
    )

    application_count = len(applications)

        # --------------------------------------------------
    # Monthly application trend
    # --------------------------------------------------
    application_trend = []
    current_month = date(start.year, start.month, 1)

    while current_month <= end:
        if current_month.month == 12:
            next_month = date(current_month.year + 1, 1, 1)
        else:
            next_month = date(
                current_month.year,
                current_month.month + 1,
                1,
            )

        month_count = sum(
            1
            for row in applications
            if row.get("application_date")
            and current_month <= getdate(row.application_date) < next_month
        )

        application_trend.append({
            "month": current_month.strftime("%b %Y"),
            "count": month_count,
        })

        current_month = next_month

    sanctioned = [
        row for row in applications
        if row.get("final_status") == "Sanctioned"
    ]

    rejected = [
        row for row in applications
        if row.get("final_status") == "Rejected"
    ]

    ready = [
        row for row in applications
        if row.get("final_status") == "Ready for Submission"
    ]

    # --------------------------------------------------
    # Leads
    # --------------------------------------------------
    leads = _read(
        "Loan Lead",
        [
            "name", "lead_date", "lead_status",
            "next_follow_up_date", "assigned_agent", "dsa_branch",
        ],
        [_date_filter("lead_date", start, end)],
        "lead_date desc",
    )

    # --------------------------------------------------
    # Disbursements
    # --------------------------------------------------
    disbursements = _read(
        "Loan Disbursement",
        [
            "name", "loan_application", "lender",
            "disbursement_date", "disbursement_status",
            "current_disbursement_amount", "total_disbursed_amount",
            "dsa_branch",
        ],
        lender_filters + [
            ["disbursement_status", "=", "Confirmed"],
            _date_filter("disbursement_date", start, end),
        ],
        "disbursement_date desc",
    )

    disbursed_amount = flt(
        sum(flt(row.get("current_disbursement_amount")) for row in disbursements),
        2,
    )

        # --------------------------------------------------
    # Monthly disbursement trend
    # --------------------------------------------------
    disbursement_trend = []
    current_month = date(start.year, start.month, 1)

    while current_month <= end:
        if current_month.month == 12:
            next_month = date(current_month.year + 1, 1, 1)
        else:
            next_month = date(
                current_month.year,
                current_month.month + 1,
                1,
            )

        monthly_rows = [
            row for row in disbursements
            if row.get("disbursement_date")
            and current_month <= getdate(row.disbursement_date) < next_month
        ]

        disbursement_trend.append({
            "month": current_month.strftime("%b %Y"),
            "amount": flt(
                sum(
                    flt(row.get("current_disbursement_amount"))
                    for row in monthly_rows
                ),
                2,
            ),
            "count": len(monthly_rows),
        })

        current_month = next_month

    pending_disbursements = _read(
        "Loan Disbursement",
        ["name", "lender", "disbursement_status", "current_disbursement_amount"],
        lender_filters + [
            ["disbursement_status", "in", ["Draft", "Pending"]]
        ],
    )

    # --------------------------------------------------
    # Commission calculations
    # --------------------------------------------------
    commissions = _read(
        "Commission Calculation",
        [
            "name", "lender", "loan_application",
            "calculation_date", "calculation_status",
            "gross_commission", "net_commission",
            "dsa_branch", "franchise", "assigned_agent",
        ],
        lender_filters + [
            _date_filter("calculation_date", start, end)
        ],
        "calculation_date desc",
    )

    commission_amount = flt(
        sum(flt(row.get("net_commission")) for row in commissions),
        2,
    )

    commission_count = len(commissions)

    # --------------------------------------------------
    # Commission invoices
    # --------------------------------------------------
    invoices = _read(
        "Commission Invoice",
        [
            "name", "lender", "invoice_date",
            "invoice_status", "invoice_total",
        ],
        lender_filters + [
            _date_filter("invoice_date", start, end)
        ],
        "invoice_date desc",
    )

    pending_invoices = [
        row for row in invoices
        if row.get("invoice_status") in ["Draft", "Pending Approval"]
    ]

    # --------------------------------------------------
    # Clawbacks
    # --------------------------------------------------
    clawbacks = _read(
        "Commission Clawback",
        [
            "name", "lender", "clawback_date",
            "recovery_status", "clawback_amount", "recovery_amount",
        ],
        lender_filters + [
            _date_filter("clawback_date", start, end)
        ],
    )

    # --------------------------------------------------
    # Document verification
    # --------------------------------------------------
    checklists = _read(
        "Document Checklist",
        ["name", "loan_application", "dsa_branch"],
        order_by="modified desc",
    )

    checklist_names = [row.name for row in checklists]

    document_items = []

    if checklist_names:
        # Child rows are restricted to the accessible parent checklists.
        document_items = frappe.get_all(
            "Document Checklist Item",
            filters={
                "parent": ["in", checklist_names],
                "parenttype": "Document Checklist",
                "parentfield": "documents",
            },
            fields=["name", "parent", "document_name", "document_status"],
            limit_page_length=MAX_ROWS,
        )

    document_statuses = [
        "Pending",
        "Received",
        "Under Verification",
        "Verified",
        "Rejected",
        "Resubmission Required",
        "Not Applicable",
    ]

    document_counts = {
        status: sum(
            1 for item in document_items
            if item.get("document_status") == status
        )
        for status in document_statuses
    }

    pending_documents = sum(
        document_counts[status]
        for status in ["Pending", "Received", "Under Verification", "Rejected", "Resubmission Required"]
    )

    # --------------------------------------------------
    # Application pipeline
    # --------------------------------------------------
    pipeline_statuses = [
        "Draft",
        "Documents Pending",
        "Ready for Submission",
        "Submitted",
        "Under Review",
        "Query Raised",
        "Sanctioned",
        "Rejected",
        "On Hold",
        "Partially Disbursed",
        "Disbursed",
        "Withdrawn",
        "Closed",
    ]

    pipeline = []

    for status in pipeline_statuses:
        count = sum(
            1 for row in applications
            if row.get("final_status") == status
        )

        pipeline.append({
            "label": status,
            "count": count,
            "route": _route(
                "Loan Application",
                {
                    "final_status": status,
                    **({"lender": selected_lender} if selected_lender else {}),
                    "application_date": ["between", date_range],
                },
            ),
        })

    # --------------------------------------------------
    # Tasks
    # --------------------------------------------------
    tasks = []

    if pending_documents:
        tasks.append({
            "label": "Documents requiring attention",
            "priority": "High",
            "count": pending_documents,
            "route": _route("Document Checklist"),
        })

    if pending_disbursements:
        tasks.append({
            "label": "Disbursements awaiting confirmation",
            "priority": "Medium",
            "count": len(pending_disbursements),
            "route": _route(
                "Loan Disbursement",
                {"disbursement_status": ["in", ["Draft", "Pending"]]},
            ),
        })

    if pending_invoices:
        tasks.append({
            "label": "Commission invoices awaiting approval",
            "priority": "Medium",
            "count": len(pending_invoices),
            "route": _route(
                "Commission Invoice",
                {"invoice_status": ["in", ["Draft", "Pending Approval"]]},
            ),
        })

    overdue_leads = [
        row for row in leads
        if row.get("next_follow_up_date")
        and getdate(row.next_follow_up_date) < getdate(nowdate())
    ]

    if overdue_leads:
        tasks.append({
            "label": "Overdue lead follow-ups",
            "priority": "High",
            "count": len(overdue_leads),
            "route": _route(
                "Loan Lead",
                {"next_follow_up_date": ["<", nowdate()]},
            ),
        })

    # --------------------------------------------------
    # Lender performance
    # --------------------------------------------------
    lenders = _read(
        "Lender",
        ["lender_name", "lender_status", "lender_type"],
        [["name", "=", selected_lender]] if selected_lender else [],
        "lender_name asc",
        1000,
    )

    performance = {}

    for row in lenders:
        performance[row.name] = {
            "lender": row.name,
            "lender_name": row.get("lender_name") or row.name,
            "status": row.get("lender_status") or "",
            "lender_type": row.get("lender_type") or "",
            "applications": 0,
            "approved": 0,
            "disbursed": 0.0,
            "commission": 0.0,
        }

    for row in applications:
        item = performance.get(row.get("lender"))
        if item:
            item["applications"] += 1
            if row.get("final_status") == "Sanctioned":
                item["approved"] += 1

    for row in disbursements:
        item = performance.get(row.get("lender"))
        if item:
            item["disbursed"] += flt(
                row.get("current_disbursement_amount")
            )

    for row in commissions:
        item = performance.get(row.get("lender"))
        if item:
            item["commission"] += flt(row.get("net_commission"))

    # --------------------------------------------------
    # KPIs
    # --------------------------------------------------
    kpis = [
        {
            "key": "applications",
            "label": "Total Applications",
            "value": application_count,
            "format": "Number",
            "route": _route("Loan Application"),
            "preview": "Applications created during the selected period.",
        },
        {
            "key": "leads",
            "label": "Total Leads",
            "value": len(leads),
            "format": "Number",
            "route": _route("Loan Lead"),
            "preview": "Leads created during the selected period.",
        },
        {
            "key": "sanctioned",
            "label": "Sanctioned Applications",
            "value": len(sanctioned),
            "format": "Number",
            "route": _route("Loan Application", {"final_status": "Sanctioned"}),
            "preview": "Applications currently sanctioned.",
        },
        {
            "key": "rejected",
            "label": "Rejected Applications",
            "value": len(rejected),
            "format": "Number",
            "route": _route("Loan Application", {"final_status": "Rejected"}),
            "preview": "Applications currently rejected.",
        },
        {
            "key": "disbursed",
            "label": "Disbursed Amount",
            "value": disbursed_amount,
            "format": "Currency",
            "route": _route("Loan Disbursement", {"disbursement_status": "Confirmed"}),
            "preview": "Confirmed disbursements during the selected period.",
        },
        {
            "key": "documents",
            "label": "Documents Requiring Attention",
            "value": pending_documents,
            "format": "Number",
            "route": _route("Document Checklist"),
            "preview": "Checklist items not yet verified or closed.",
        },
        {
            "key": "commission",
            "label": "Net Commission Calculated",
            "value": commission_amount,
            "format": "Currency",
            "route": _route("Commission Calculation"),
            "preview": "Net commission across calculation records in the selected period.",
        },
        {
            "key": "invoices",
            "label": "Pending Commission Invoices",
            "value": len(pending_invoices),
            "format": "Number",
            "route": _route(
                "Commission Invoice",
                {"invoice_status": ["in", ["Draft", "Pending Approval"]]},
            ),
            "preview": "Invoices awaiting approval.",
        },
    ]

    return {
        "from_date": str(start),
        "to_date": str(end),
        "lender": selected_lender,
        "currency": "INR",
        "data": {
            "kpis": kpis,
            "application_trend": application_trend,
            "disbursement_trend": disbursement_trend,
            "pipeline": pipeline,
            "tasks": tasks,
            "lenders": sorted(
                performance.values(),
                key=lambda item: (
                    -item["applications"],
                    item["lender_name"],
                ),
            ),
            "disbursements": {
                "amount": disbursed_amount,
                "count": len(disbursements),
                "average": flt(
                    disbursed_amount / len(disbursements), 2
                ) if disbursements else 0,
            },
            "commissions": {
                "amount": commission_amount,
                "count": commission_count,
            },
            "query_count": 0,
            "documents": document_counts,
            "clawbacks": {
                "count": len(clawbacks),
                "amount": flt(
                    sum(flt(row.get("clawback_amount")) for row in clawbacks),
                    2,
                ),
            },
            "ready_for_submission": len(ready),
        },
    }


@frappe.whitelist()
def search(txt=""):
    _guard()

    txt = (txt or "").strip().replace("%", "").replace("_", "")[:60]

    if len(txt) < 2:
        return []

    like = f"%{txt}%"

    specs = [
        ("Loan Lead", ["lead_title", "customer_name", "mobile_number"], "lead_title", "lead_status"),
        ("Loan Customer", ["customer_name", "mobile_number", "email"], "customer_name", "customer_status"),
        ("Loan Application", ["name", "lender_application_number"], None, "final_status"),
        ("Loan Disbursement", ["name", "lender_reference_number"], None, "disbursement_status"),
        ("Commission Calculation", ["name"], None, "calculation_status"),
        ("Lender", ["lender_name", "lender_code"], "lender_name", "lender_status"),
        ("Franchise", ["franchise_name", "franchise_code"], "franchise_name", "franchise_status"),
        ("DSA Branch", ["branch_name", "branch_code"], "branch_name", "branch_status"),
    ]

    results = []

    for doctype, match_fields, title_field, sub_field in specs:
        if not _has_doctype(doctype) or not frappe.has_permission(doctype, "read"):
            continue

        available = _fields(doctype)
        columns = [field for field in match_fields if field in available]

        if not columns:
            continue

        selected = ["name"]

        for field in [title_field, sub_field]:
            if field and field in available:
                selected.append(field)

        rows = frappe.get_list(
            doctype,
            fields=list(dict.fromkeys(selected)),
            or_filters=[[field, "like", like] for field in columns],
            order_by="modified desc",
            limit_page_length=5,
        )

        for row in rows:
            results.append({
                "doctype": doctype,
                "name": row.name,
                "title": row.get(title_field) or row.name if title_field else row.name,
                "sub": row.get(sub_field) or "" if sub_field else "",
            })

    return results

@frappe.whitelist()
def get_notifications():
    _guard()
    if not _has_doctype("Notification Log") or not frappe.has_permission("Notification Log", "read"):
        return {"unread": 0, "items": []}
    user = frappe.session.user
    filters = {"for_user": user}
    rows = frappe.get_list("Notification Log", filters=filters, fields=["name", "subject", "read", "creation", "document_type", "document_name"], order_by="creation desc", limit_page_length=20)
    return {
        "unread": sum(1 for row in rows if not row.get("read")),
        "items": [{"subject": strip_html_tags(row.get("subject") or ""), "read": cint(row.get("read")), "creation": str(row.get("creation") or ""), "document_type": row.get("document_type") or "", "document_name": row.get("document_name") or ""} for row in rows],
    }
