// Franchise Branch Dashboard: the Franchise Branch Manager role's own dashboard. UI in public/js/franchise_dashboard.js,
// data from dsa_loan.dsa_loan_portal.franchise_dashboard (limited to what this person may see).
frappe.pages["franchise-branch-dashboard"].on_page_load = function (wrapper) {
	frappe.require(["/assets/dsa_loan/js/franchise_dashboard.js", "/assets/dsa_loan/css/franchise_dashboard.css"], () => {
		wrapper.franchise_dashboard = new dsa_loan.FranchiseDashboard(wrapper, "branch");
	});
};

frappe.pages["franchise-branch-dashboard"].on_page_show = function (wrapper) {
	if (wrapper.franchise_dashboard && wrapper.franchise_dashboard_shown) wrapper.franchise_dashboard.refresh();
	wrapper.franchise_dashboard_shown = true;
};
