// Role-aware Overview for the DSA Loan Management Dashboard.

import { icon, esc, go, open_doc, store, fmt, money, num, pill, empty, unavailable } from "./util";
import { Chart } from "frappe-charts/dist/frappe-charts.esm.js";

const PRESET_SHORT = {
    today: "Today",
    this_week: "Week",
    this_month: "Month",
    last_month: "Last month",
    this_quarter: "Quarter",
    this_year: "Year",
    custom: "Custom",
};

const KPI_ICONS = {
    lenders: "landmark",
    active_lenders: "check-circle",
    applications: "file-text",
    leads: "users",
    sanctioned: "badge-check",
    approved: "badge-check",
    rejected: "x-circle",
    disbursed: "wallet",
    commission: "percent",
    documents: "folder-check",
    invoices: "receipt",
    queries: "message-circle",
};

const dstr = (value) =>
    value
        ? new Date(`${value}T00:00:00`).toLocaleDateString("en-IN", {
              day: "2-digit",
              month: "short",
              year: "numeric",
          })
        : "—";

// Distinct role workspaces: each role sees only the sections relevant to its job.
const ROLE_LAYOUTS = {
    "DSA Admin": {
        sections: ["pipeline", "tasks", "lenders", "disbursements", "commissions", "documents"],
        kpis: [
            "applications",
            "leads",
            "sanctioned",
            "rejected",
            "disbursed",
            "documents",
            "commission",
            "invoices",
        ],
    },
    "System Manager": {
        sections: ["pipeline", "tasks", "lenders", "disbursements", "commissions", "documents"],
        kpis: [
            "applications",
            "leads",
            "sanctioned",
            "rejected",
            "disbursed",
            "documents",
            "commission",
            "invoices",
        ],
    },
    "DSA Operations Manager": {
        sections: ["pipeline", "tasks", "disbursements", "documents"],
        kpis: ["applications", "leads", "sanctioned", "rejected", "documents", "disbursed"],
    },
    "Branch Manager": {
        sections: ["pipeline", "tasks", "lenders", "disbursements"],
        kpis: ["applications", "leads", "sanctioned", "rejected", "disbursed"],
    },
    "DSA Agent": {
        sections: ["pipeline", "tasks", "disbursements"],
        kpis: ["leads", "applications", "sanctioned", "rejected", "disbursed"],
    },
    "Document Verifier": {
        sections: ["tasks", "documents"],
        kpis: ["documents"],
    },
    "DSA Accounts": {
        sections: ["tasks", "disbursements", "commissions"],
        kpis: ["disbursed", "commission", "invoices"],
    },
    "Franchise Partner": {
        sections: ["pipeline", "tasks", "lenders", "disbursements", "commissions"],
        kpis: ["applications", "leads", "sanctioned", "disbursed", "commission"],
    },
    "Franchise Manager": {
        sections: ["pipeline", "tasks", "documents", "disbursements"],
        kpis: ["applications", "leads", "documents", "disbursed"],
    },
    "Franchise Staff": {
        sections: ["pipeline", "tasks", "documents"],
        kpis: ["leads", "applications", "documents"],
    },
};

export class Overview {
    constructor(main, ctx, on_change) {
        this.main = main;
        this.ctx = ctx;
        this.on_change = on_change;
        this.charts = {};
        this.tab = "amount";

        const saved = store("dsa-dashboard-range") || {};
        const validPreset = (ctx.presets || []).some(
            (item) => item.value === saved.preset
        );

        this.state = {
            preset: validPreset ? saved.preset : ctx.default_preset || "this_month",
            from: saved.from || "",
            to: saved.to || "",
            lender: (ctx.lenders || []).some((item) => item.value === saved.lender)
                ? saved.lender
                : ctx.default_lender || "",
        };

        if (this.state.preset === "custom" && !(this.state.from && this.state.to)) {
            this.state.preset = ctx.default_preset || "this_month";
        }

        this.render_frame();

        this.main.addEventListener("click", (event) => this.on_click(event));
        this.main.addEventListener("change", (event) => this.on_input(event));
    }

    active_role() {
        const roles = this.ctx.roles || [];
        const order = [
            "DSA Admin",
            "System Manager",
            "DSA Operations Manager",
            "DSA Accounts",
            "Branch Manager",
            "Franchise Partner",
            "Franchise Manager",
            "DSA Agent",
            "Franchise Staff",
            "Document Verifier",
        ];

        return order.find((role) => roles.includes(role)) || "DSA Agent";
    }

    role_layout() {
        return ROLE_LAYOUTS[this.active_role()] || ROLE_LAYOUTS["DSA Agent"];
    }

    apply_role_layout() {
        const visible = new Set(this.role_layout().sections);

        const sections = {
            pipeline: this.main.querySelector('[data-anchor="pipeline"] .dl-card:first-child'),
            tasks: this.main.querySelector('[data-anchor="pipeline"] .dl-card:last-child'),
            lenders: this.main.querySelector('[data-anchor="lenders"]'),
            disbursements: this.main.querySelector('[data-anchor="money"] .dl-card:first-child'),
            commissions: this.main.querySelector('[data-anchor="money"] .dl-card:last-child'),
            documents: this.main.querySelector('[data-anchor="documents"]'),
        };

        Object.entries(sections).forEach(([key, node]) => {
            if (node) node.hidden = !visible.has(key);
        });

        const pipelineGrid = this.main.querySelector('[data-anchor="pipeline"]');
        const moneyGrid = this.main.querySelector('[data-anchor="money"]');

        if (pipelineGrid) {
            pipelineGrid.hidden = !visible.has("pipeline") && !visible.has("tasks");
        }

        if (moneyGrid) {
            moneyGrid.hidden = !visible.has("disbursements") && !visible.has("commissions");
        }

        const quickRow = this.main.querySelector("[data-quickrow]");
        if (quickRow) quickRow.hidden = !(this.ctx.quick_actions || []).length;
    }

    dashboard_title() {
        const titles = [
            ["DSA Admin", "DSA Administration Dashboard"],
            ["DSA Operations Manager", "Operations Dashboard"],
            ["Branch Manager", "Branch Performance Dashboard"],
            ["DSA Agent", "My Sales Dashboard"],
            ["Document Verifier", "Document Verification Dashboard"],
            ["DSA Accounts", "Accounts & Finance Dashboard"],
            ["Franchise Partner", "Franchise Performance Dashboard"],
            ["Franchise Manager", "Franchise Management Dashboard"],
            ["Franchise Staff", "Franchise Operations Dashboard"],
            ["System Manager", "DSA Management Dashboard"],
        ];

        const match = titles.find(([role]) => role === this.active_role());
        return __(match ? match[1] : "DSA Dashboard");
    }

    dashboard_description() {
        const role = this.active_role();

        if (role === "Document Verifier") {
            return __("Monitor document verification and resubmission.");
        }

        if (role === "DSA Accounts") {
            return __("Monitor commissions, invoices, payouts and settlements.");
        }

        if (role === "DSA Agent") {
            return __("Track your leads, applications and disbursements.");
        }

        if (role === "Branch Manager") {
            return __("Monitor branch applications, agents and performance.");
        }

        if (role === "Franchise Partner") {
            return __("Monitor franchise applications, disbursements and earnings.");
        }

        if (role === "Franchise Manager") {
            return __("Monitor franchise operations and team performance.");
        }

        if (role === "Franchise Staff") {
            return __("Track franchise applications and documents.");
        }

        if (role === "DSA Operations Manager") {
            return __("Monitor applications, verification and disbursement operations.");
        }

        return __(
            "Monitor DSA applications, customers, documents, disbursements and commissions."
        );
    }

    args() {
        const args = {
            preset: this.state.preset,
            lender: this.state.lender,
        };

        if (this.state.preset === "custom") {
            args.from_date = this.state.from;
            args.to_date = this.state.to;
        }

        return args;
    }

    persist() {
        store("dsa-dashboard-range", { ...this.state });
    }

    render_frame() {
        const today = new Date();

        const dateLabel = today.toLocaleDateString("en-IN", {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric",
        });

        const presets = (this.ctx.presets || [])
            .map(
                (item) =>
                    `<button class="${item.value === this.state.preset ? "dl-on" : ""}" data-preset="${esc(item.value)}">${esc(__(PRESET_SHORT[item.value] || item.label))}</button>`
            )
            .join("");

        const lenders = (this.ctx.lenders || [])
            .map(
                (item) =>
                    `<option value="${esc(item.value)}" ${item.value === this.state.lender ? "selected" : ""}>${esc(item.label)}</option>`
            )
            .join("");

        const quick = (this.ctx.quick_actions || [])
            .slice(0, 5)
            .map(
                (item, index) =>
                    `<button class="dl-chip" data-qa="${index}">${icon(item.icon || "plus")}${esc(__(item.label))}</button>`
            )
            .join("");

        this.main.innerHTML = `
            <div class="dl-wrap">
                <section class="dl-head" data-anchor="top">
                    <div>
                        <div class="dl-eyebrow">${esc(dateLabel)}</div>
                        <h1>${this.dashboard_title()}</h1>
                        <p>${this.dashboard_description()}</p>
                    </div>

                    <div class="dl-controls">
                        <label class="dl-select" title="${__("Filter by lender")}">
                            ${icon("landmark")}
                            <select data-lender>${lenders}</select>
                        </label>

                        <div class="dl-seg" role="group" aria-label="${__("Date range")}">
                            ${presets}
                        </div>

                        <div class="dl-custom" hidden>
                            <input type="date" data-from value="${esc(this.state.from)}" aria-label="${__("From date")}">
                            <span>→</span>
                            <input type="date" data-to value="${esc(this.state.to)}" aria-label="${__("To date")}">
                            <button class="dl-btn" data-apply>${__("Apply")}</button>
                        </div>

                        <button class="dl-icon-btn" data-reset title="${__("Reset filters")}" aria-label="${__("Reset filters")}">${icon("x")}</button>
                        <button class="dl-icon-btn" data-refresh title="${__("Refresh")}" aria-label="${__("Refresh")}">${icon("refresh")}</button>
                    </div>
                </section>

                <div class="dl-range-line" data-range></div>
                <div class="dl-alert" data-error hidden></div>

                <div class="dl-quick-row" data-quickrow>
                    <span class="dl-quick-label">${__("Quick actions")}</span>
                    ${quick}
                </div>

                <section class="dl-hero" data-sec="kpis">${this.skeleton(8)}</section>

                <section class="dl-card dl-chart-card" data-anchor="application-trend">
                    <header class="dl-chart-header">
                        <div>
                            <h2>${__("Monthly Application Trend")}</h2>
                            <span class="dl-sub">${__("Application activity during the selected period")}</span>
                        </div>
                        <span class="dl-chart-badge">${__("Live Data")}</span>
                    </header>

                    <div class="dl-chart-content">
                        <div data-chart="application-trend"></div>
                    </div>
                </section>

                <div class="dl-grid dl-g-pipe" data-anchor="pipeline">
                    <section class="dl-card">
                        <header><h2>${__("Application Pipeline")}</h2></header>
                        <div data-sec="pipeline">${this.skeleton(1, "dl-sk-lg")}</div>
                    </section>

                    <section class="dl-card">
                        <header><h2>${__("Needs Attention")}</h2></header>
                        <div data-sec="tasks">${this.skeleton(1, "dl-sk-lg")}</div>
                    </section>
                </div>

                <section class="dl-card" data-anchor="lenders">
                    <header>
                        <h2>${__("Lender Performance")}</h2>
                        <span class="dl-sub" data-sub="lenders"></span>
                    </header>
                    <div data-sec="lenders">${this.skeleton(1, "dl-sk-lg")}</div>
                </section>

                <div class="dl-grid dl-g-2" data-anchor="money">
                    <section class="dl-card">
                        <header>
                            <h2>${__("Disbursements")}</h2>
                            <span class="dl-sub">${__("Confirmed records")}</span>
                        </header>
                        <div data-sec="disbursements">${this.skeleton(1, "dl-sk-lg")}</div>
                    </section>

                    <section class="dl-card">
                        <header>
                            <h2>${__("Commissions")}</h2>
                            <span class="dl-sub">${__("Commission calculations")}</span>
                        </header>
                        <div data-sec="commissions">${this.skeleton(1, "dl-sk-lg")}</div>
                    </section>
                </div>

                <section class="dl-card" data-anchor="documents">
                    <header>
                        <h2>${__("Document Verification")}</h2>
                        <span class="dl-sub">${__("Checklist status overview")}</span>
                    </header>
                    <div data-sec="documents">${this.skeleton(1, "dl-sk-lg")}</div>
                </section>

                <footer class="dl-foot" data-foot>
                    ${__("Read-only overview. Operational updates are available on the dedicated pages.")}
                </footer>

                <div class="dl-modal-host" data-modal-host></div>
            </div>`;

        this.sync_custom();
        this.apply_role_layout();
    }

    skeleton(count, cls = "") {
        return Array.from({ length: count }, () => `<div class="dl-sk ${cls}"></div>`).join("");
    }

    sec(name) {
        return this.main.querySelector(`[data-sec="${name}"]`);
    }

    set_loading(on) {
        this.main.classList.toggle("dl-loading", !!on);
        if (on) this.main.querySelector("[data-error]").hidden = true;
    }

    set_error() {
        this.set_loading(false);

        const el = this.main.querySelector("[data-error]");
        el.hidden = false;
        el.innerHTML = `${icon("alert-circle")}<span>${__("Could not load dashboard data.")}</span><button class="dl-btn" data-refresh>${__("Retry")}</button>`;
    }

    sync_custom() {
        const custom = this.main.querySelector(".dl-custom");

        if (custom) {
            custom.hidden = this.state.preset !== "custom";
        }

        this.main
            .querySelectorAll("[data-preset]")
            .forEach((button) =>
                button.classList.toggle("dl-on", button.dataset.preset === this.state.preset)
            );
    }

    on_click(event) {
        const target = event.target.closest("button, [data-route], [data-open]");

        if (!target || !this.main.contains(target)) return;

        if (target.dataset.preset) {
            this.state.preset = target.dataset.preset;
            this.sync_custom();

            if (this.state.preset !== "custom") {
                this.persist();
                this.on_change();
            }

            return;
        }

        if (target.hasAttribute("data-apply")) {
            const from = this.main.querySelector("[data-from]").value;
            const to = this.main.querySelector("[data-to]").value;

            if (!from || !to) {
                return frappe.show_alert({
                    message: __("Choose both dates."),
                    indicator: "orange",
                });
            }

            if (from > to) {
                return frappe.show_alert({
                    message: __("From date must be on or before To date."),
                    indicator: "red",
                });
            }

            this.state.from = from;
            this.state.to = to;
            this.persist();
            return this.on_change();
        }

        if (target.hasAttribute("data-reset")) {
            this.state = {
                preset: this.ctx.default_preset || "this_month",
                from: "",
                to: "",
                lender: "",
            };

            const select = this.main.querySelector("[data-lender]");
            if (select) select.value = "";

            this.sync_custom();
            this.persist();
            return this.on_change();
        }

        if (target.hasAttribute("data-refresh")) {
            return this.on_change();
        }

        if (target.dataset.qa !== undefined) {
            const action = (this.ctx.quick_actions || [])[Number(target.dataset.qa)];
            if (action && action.doctype) return frappe.new_doc(action.doctype);
        }

        if (target.dataset.kpi !== undefined) {
            return this.show_kpi(Number(target.dataset.kpi));
        }

        if (target.hasAttribute("data-modal-close")) {
            this.main.querySelector("[data-modal-host]").innerHTML = "";
            return;
        }

        if (target.hasAttribute("data-modal-open")) {
            const spec = this.modalRoute;
            if (spec) go(spec);
            this.main.querySelector("[data-modal-host]").innerHTML = "";
            return;
        }

        if (target.dataset.route) {
            try {
                return go(JSON.parse(target.dataset.route));
            } catch (error) {
                console.error(error);
            }
        }

        if (target.dataset.open && target.dataset.name) {
            return open_doc(target.dataset.open, target.dataset.name);
        }
    }

    on_input(event) {
        if (event.target.matches("[data-lender]")) {
            this.state.lender = event.target.value;
            this.persist();
            this.on_change();
        }
    }

    route_attr(route) {
        return route ? `data-route='${esc(JSON.stringify(route))}'` : "disabled";
    }

    show_kpi(index) {
        const item = (this.d?.kpis || [])[index];
        if (!item) return;

        this.modalRoute = item.route;

        const value = item.format === "Currency" ? money(item.value) : num(item.value);

        this.main.querySelector("[data-modal-host]").innerHTML =
            `<div class="dl-modal-backdrop" data-modal-close>
                <section class="dl-card dl-modal" role="dialog" aria-modal="true" aria-label="${esc(__(item.label))}">
                    <header>
                        <h2>${esc(__(item.label))}</h2>
                        <button class="dl-icon-btn" data-modal-close aria-label="${__("Close")}">${icon("x")}</button>
                    </header>
                    <div class="dl-modal-value">${esc(value)}</div>
                    <p>${esc(__(item.preview || "Live records matching the current filters."))}</p>
                    <div class="dl-modal-actions">
                        <button class="dl-btn" data-modal-close>${__("Close")}</button>
                        <button class="dl-btn dl-btn-primary" data-modal-open>${__("View records")}</button>
                    </div>
                </section>
            </div>`;
    }

    render(response) {
        this.resp = response;
        this.d = response.data || {};

        this.set_loading(false);

        this.main.querySelector("[data-range]").innerHTML =
            `${icon("calendar")}<span>${dstr(response.from_date)} – ${dstr(response.to_date)}</span><i></i><span>${esc(response.lender || __("All Lenders"))}</span>`;

        const allowedKpis = new Set(this.role_layout().kpis);

        this.render_kpis((this.d.kpis || []).filter((item) => allowedKpis.has(item.key)));
        this.render_pipeline(this.d.pipeline || []);
        this.render_tasks(this.d.tasks || []);
        this.render_lenders(this.d.lenders || []);
        this.render_disbursements(this.d.disbursements || {});
        this.render_disbursement_trend(
        this.d.disbursement_trend || []);
        this.render_commissions(this.d.commissions || {});
        this.render_documents(this.d.documents || {});
        this.render_application_trend(this.d.application_trend || []);
    }

    render_kpis(items) {
        const el = this.sec("kpis");

        el.innerHTML = items
            .map(
                (item, index) =>
                    `<button class="dl-hero-cell" data-kpi="${index}">
                        <div class="dl-hero-top">
                            <span class="dl-ico">${icon(KPI_ICONS[item.key] || "chart")}</span>
                            <span class="dl-hero-label">${esc(__(item.label))}</span>
                        </div>
                        <div class="dl-hero-value">${esc(item.format === "Currency" ? money(item.value) : num(item.value))}</div>
                        <div class="dl-hero-meta">${__("Click for details")}</div>
                    </button>`
            )
            .join("");
    }

    render_pipeline(stages) {
        const el = this.sec("pipeline");

        if (!stages.length) {
            return (el.innerHTML = empty(__("No application stages found.")));
        }

        const max = Math.max(1, ...stages.map((item) => item.count || 0));

        el.innerHTML = `<ul class="dl-bars">${stages
            .map(
                (item) =>
                    `<li>
                        <button ${this.route_attr(item.route)}>
                            <span class="dl-bar-l">${esc(__(item.label))}</span>
                            <span class="dl-bar"><span style="width:${Math.round(((item.count || 0) / max) * 100)}%"></span></span>
                            <b>${num(item.count)}</b>
                        </button>
                    </li>`
            )
            .join("")}</ul>`;
    }

    render_tasks(tasks) {
        const el = this.sec("tasks");

        if (!tasks.length) {
            return (el.innerHTML = empty(
                __("Nothing needs attention right now."),
                "check-circle"
            ));
        }

        el.innerHTML = `<ul class="dl-tasks">${tasks
            .map(
                (item) =>
                    `<li>
                        <button ${this.route_attr(item.route)}>
                            <i class="dl-dot dl-p-${String(item.priority || "Medium").toLowerCase()}"></i>
                            <span class="dl-task-l">${esc(__(item.label))}<small>${esc(__(item.priority || "Medium"))}</small></span>
                            <b>${num(item.count)}</b>
                        </button>
                    </li>`
            )
            .join("")}</ul>`;
    }

    render_lenders(rows) {
        const el = this.sec("lenders");

        this.main.querySelector('[data-sub="lenders"]').textContent =
            `${rows.length} ${__("lenders")}`;

        if (!rows.length) {
            return (el.innerHTML = empty(__("No lender records found."), "landmark"));
        }

        eel.innerHTML = `
    <div class="dl-chart-header">
        <div>
            <h2>${__("Applications by Lender")}</h2>
            <span class="dl-sub">${__("Total applications compared with approved applications")}</span>
        </div>
        <span class="dl-chart-badge">${__("Performance")}</span>
    </div>

    <div class="dl-chart-content">
        <div data-chart="lender-performance"></div>
    </div>

    <div class="dl-table-wrap">
            <table class="dl-table">
                <thead>
                    <tr>
                        <th>${__("Lender")}</th>
                        <th>${__("Status")}</th>
                        <th>${__("Type")}</th>
                        <th class="r">${__("Applications")}</th>
                        <th class="r">${__("Approved")}</th>
                        <th class="r">${__("Disbursed")}</th>
                        <th class="r">${__("Net Commission")}</th>
                    </tr>
                </thead>
                <tbody>
                    ${rows
                        .map(
                            (row) =>
                                `<tr>
                                    <td><button class="dl-link dl-strong" data-open="Lender" data-name="${esc(row.lender)}">${esc(row.lender_name)}</button></td>
                                    <td>${row.status ? pill(row.status) : "—"}</td>
                                    <td>${esc(row.lender_type || "—")}</td>
                                    <td class="r">${num(row.applications)}</td>
                                    <td class="r">${num(row.approved)}</td>
                                    <td class="r">${money(row.disbursed)}</td>
                                    <td class="r">${money(row.commission)}</td>
                                </tr>`
                        )
                        .join("")}
                </tbody>
            </table>
        </div>`;
    }

    render_disbursements(data) {
        const el = this.sec("disbursements");

                el.innerHTML = `
            <div class="dl-statline">
                <div><b>${money(data.amount || 0)}</b><span>${__("Confirmed amount")}</span></div>
                <div><b>${num(data.count || 0)}</b><span>${__("Confirmed records")}</span></div>
                <div><b>${money(data.average || 0)}</b><span>${__("Average disbursement")}</span></div>
            </div>

            <div class="dl-chart-header">
                <div>
                    <h2>${__("Monthly Disbursement Trend")}</h2>
                    <span class="dl-sub">${__("Confirmed disbursement amount by month")}</span>
                </div>
                <span class="dl-chart-badge">${__("Monthly")}</span>
            </div>

            <div class="dl-chart-content">
                <div data-chart="disbursement-trend"></div>
            </div>

            <button class="dl-link" data-route='${esc(JSON.stringify({
                doctype: "Loan Disbursement",
                filters: { disbursement_status: "Confirmed" },
            }))}'>${__("View disbursements")}</button>`;
    }
        render_disbursement_trend(rows) {
        const container = this.main.querySelector(
            '[data-chart="disbursement-trend"]'
        );

        if (!container) return;

        if (this.charts.disbursementTrend) {
            this.charts.disbursementTrend.destroy();
            this.charts.disbursementTrend = null;
        }

        container.innerHTML = "";

        if (!rows.length) {
            container.innerHTML = empty(
                __("No disbursement trend data available."),
                "chart"
            );
            return;
        }

        const labels = rows.map((row) => row.month);
        const values = rows.map(
    (row) => Number(row.amount || 0) / 100000
    );

        this.charts.disbursementTrend = new Chart(container, {
            data: {
                labels,
                datasets: [
                    {
                        name: __("Disbursement Amount (₹ Lakhs)"),
                        values,
                    },
                ],
            },

            type: "bar",
            height: 280,
            colors: ["#0D9488"],
            animate: true,
            showLegend: false,

            axisOptions: {
                xAxisMode: "tick",
                yAxisMode: "span",
                xIsSeries: true,
            },

            barOptions: {
                spaceRatio: 0.35,
            },

            tooltipOptions: {
                formatTooltipX: (value) => value,
                formatTooltipY: (value) =>
                `₹${Number(value).toFixed(2)} L`,
            },
        });
    }
    render_documents(data) {
        const el = this.sec("documents");

        const statuses = [
            ["Pending", __("Pending")],
            ["Received", __("Received")],
            ["Under Verification", __("Under Verification")],
            ["Verified", __("Verified")],
            ["Rejected", __("Rejected")],
            ["Resubmission Required", __("Resubmission Required")],
            ["Not Applicable", __("Not Applicable")],
        ];

        const total = statuses.reduce(
            (sum, [key]) => sum + Number(data[key] || 0),
            0
        );

        el.innerHTML = `
            <div class="dl-statline">
                <div><b>${num(data["Pending"] || 0)}</b><span>${__("Pending")}</span></div>
                <div><b>${num(data["Received"] || 0)}</b><span>${__("Received")}</span></div>
                <div><b>${num(data["Under Verification"] || 0)}</b><span>${__("Under Verification")}</span></div>
                <div><b>${num(data["Verified"] || 0)}</b><span>${__("Verified")}</span></div>
            </div>

            <div class="dl-statline">
                <div><b>${num(data["Rejected"] || 0)}</b><span>${__("Rejected")}</span></div>
                <div><b>${num(data["Resubmission Required"] || 0)}</b><span>${__("Resubmission Required")}</span></div>
                <div><b>${num(data["Not Applicable"] || 0)}</b><span>${__("Not Applicable")}</span></div>
                <div><b>${num(total)}</b><span>${__("Total Checklist Items")}</span></div>
            </div>

            <button class="dl-link" data-route='${esc(JSON.stringify({
                doctype: "Document Checklist",
            }))}'>
                ${__("View Document Checklists")}
            </button>`;
    }

    render_commissions(data) {
        const el = this.sec("commissions");

        el.innerHTML = `
            <div class="dl-statline">
                <div><b>${money(data.amount || 0)}</b><span>${__("Net commission")}</span></div>
                <div><b>${num(data.count || 0)}</b><span>${__("Calculation records")}</span></div>
            </div>
            <p class="dl-note">${__("Based on commission calculation records for the selected period.")}</p>
            <button class="dl-link" data-route='${esc(JSON.stringify({
                doctype: "Commission Calculation",
            }))}'>${__("View commission calculations")}</button>`;
    }

    render_application_trend(rows) {
        const container = this.main.querySelector(
            '[data-chart="application-trend"]'
        );

        if (!container) return;

        // Destroy the previous chart when filters are changed.
        if (this.charts.applicationTrend) {
            this.charts.applicationTrend.destroy();
            this.charts.applicationTrend = null;
        }

        container.innerHTML = "";

        if (!rows.length) {
            container.innerHTML = empty(
                __("No application trend data available."),
                "chart"
            );
            return;
        }

        const labels = rows.map((row) => row.month);
        const values = rows.map((row) => Number(row.count || 0));

        this.charts.applicationTrend = new Chart(container, {
            data: {
                labels,
                datasets: [
                    {
                        name: __("Applications"),
                        values,
                    },
                ],
            },

            type: "line",
            height: 280,
            colors: ["#2563EB"],
            animate: true,
            showLegend: false,

            axisOptions: {
                xAxisMode: "tick",
                yAxisMode: "span",
                xIsSeries: true,
            },

            lineOptions: {
            spline: 0,
            regionFill: 1,
            hideDots: 0,
            },

            tooltipOptions: {
                formatTooltipX: (value) => value,
                formatTooltipY: (value) =>
                    `${value} ${__("Applications")}`,
            },
        });
    }
}