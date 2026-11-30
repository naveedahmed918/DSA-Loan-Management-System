// DSA Admin Dashboard: the whole business (every branch and franchise, pipeline, commission, payouts).
// Same design as the franchise dashboards: UI in public/js/franchise_dashboard.js (view "admin"),
// data from dsa_loan.dsa_loan_portal.franchise_dashboard.get_dashboard.
frappe.pages["dsa-admin-dashboard"].on_page_load = function (wrapper) {
	frappe.require(["/assets/dsa_loan/js/franchise_dashboard.js", "/assets/dsa_loan/css/franchise_dashboard.css"], () => {
		wrapper.franchise_dashboard = new dsa_loan.FranchiseDashboard(wrapper, "admin");
	});
};

frappe.pages["dsa-admin-dashboard"].on_page_show = function (wrapper) {
	if (wrapper.franchise_dashboard && wrapper.franchise_dashboard_shown) wrapper.franchise_dashboard.refresh();
	wrapper.franchise_dashboard_shown = true;
};
