"""The purple DSA Admin Dashboard V2 page is retired; dsa-admin-dashboard (same design as the franchise dashboards)
replaces it."""

import frappe


def execute():
	if frappe.db.exists("Page", "dsa-admin-dashboard-v2"):
		frappe.delete_doc("Page", "dsa-admin-dashboard-v2", force=True, ignore_permissions=True)
