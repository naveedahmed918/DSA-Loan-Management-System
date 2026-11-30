// Role dashboards: DSA Admin, DSA Accounts, Document Verifier, DSA Branch Manager, DSA Agent and the three franchise
// roles. Loaded by the pages in dsa_loan_portal/page/*_dashboard, one view per role (see CONFIG).
// Data: dsa_loan.dsa_loan_portal.franchise_dashboard.get_dashboard - already limited to what the person may see.
frappe.provide("dsa_loan");

(() => {
	const esc = (v) => frappe.utils.escape_html(v == null ? "" : String(v));

	function money(v) {
		v = flt(v);
		const a = Math.abs(v);
		if (a >= 1e7) return `₹${(v / 1e7).toFixed(2).replace(/\.?0+$/, "")} Cr`;
		if (a >= 1e5) return `₹${(v / 1e5).toFixed(2).replace(/\.?0+$/, "")} L`;
		return `₹${Math.round(v).toLocaleString("en-IN")}`;
	}
	const show = (kpi) => (kpi.kind === "money" ? money(kpi.value) : kpi.kind === "percent" ? `${kpi.value}%` : esc(kpi.value));
	const day = (d) => (d ? frappe.datetime.str_to_user(d) : "");

	// ------------------------------------------------------------ icons (stroke icons, 24x24)
	const ICONS = {
		"user-plus": '<path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/><path d="M20 8v6M23 11h-6"/>',
		users: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
		file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h5"/>',
		percent: '<path d="M19 5 5 19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
		check: '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="M22 4 12 14.01l-3-3"/>',
		wallet: '<path d="M20 12V8H6a2 2 0 0 1 0-4h12v4"/><path d="M4 6v12a2 2 0 0 0 2 2h14v-4"/><path d="M18 12a2 2 0 0 0 0 4h4v-4z"/>',
		coins: '<circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18M7 6h1v4"/>',
		clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
		send: '<path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7z"/>',
		landmark: '<path d="M3 22h18M6 18v-7M10 18v-7M14 18v-7M18 18v-7M12 2l8 5H4z"/>',
		trending: '<path d="m23 6-9.5 9.5-5-5L1 18"/><path d="M17 6h6v6"/>',
		shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
		phone: '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.12 4.18 2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/>',
		upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
		redo: '<path d="M1 4v6h6"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/>',
		message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
		alert: '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><path d="M12 9v4M12 17h.01"/>',
		inbox: '<path d="M22 12h-6l-2 3h-4l-2-3H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
		building: '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M12 6h.01M16 6h.01M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01"/>',
		chart: '<path d="M18 20V10M12 20V4M6 20v-6"/>',
		branch: '<path d="M6 3v12"/><circle cx="18" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M18 9a9 9 0 0 1-9 9"/>',
		calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
		arrow: '<path d="M7 17 17 7M7 7h10v10"/>',
		sparkle: '<path d="M12 3l1.9 5.8L20 10.7l-5.6 3.2L12 21l-2.4-7.1L4 10.7l6.1-1.9z"/>',
		pin: '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
	};
	const icon = (name, cls = "") =>
		`<svg class="fd-ic ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ICONS.sparkle}</svg>`;

	// KPI key -> [icon, tone]
	const KPI_LOOK = {
		partner: { leads: ["user-plus", "violet"], apps: ["file", "blue"], conversion: ["percent", "teal"],
			sanctioned: ["check", "green"], disbursed: ["wallet", "emerald"], earned: ["coins", "amber"], due: ["clock", "rose"] },
		branch: { open: ["file", "blue"], ready: ["send", "violet"], lender: ["landmark", "teal"], awaiting: ["wallet", "amber"],
			disbursed: ["trending", "green"], verify: ["shield", "rose"] },
		agent: { leads: ["user-plus", "violet"], follow: ["phone", "amber"], progress: ["file", "blue"], upload: ["upload", "teal"],
			redo: ["redo", "rose"], disbursed: ["check", "green"] },
		admin: { leads: ["user-plus", "violet"], apps: ["file", "blue"], sanctioned: ["check", "teal"], disbursed: ["wallet", "emerald"],
			earned: ["percent", "violet"], received: ["coins", "green"], outstanding: ["clock", "amber"], settle: ["users", "rose"] },
		accounts: { disbursed: ["wallet", "emerald"], earned: ["percent", "violet"], received: ["coins", "green"],
			outstanding: ["clock", "amber"], invoices: ["file", "blue"], payouts: ["landmark", "teal"], clawback: ["redo", "rose"],
			settle: ["users", "violet"] },
		verifier: { verify: ["inbox", "violet"], under: ["shield", "blue"], redo: ["redo", "rose"], pending: ["upload", "amber"],
			done: ["percent", "teal"], complete: ["check", "green"] },
	};
	KPI_LOOK.dsa_branch = { ...KPI_LOOK.branch, commission: ["percent", "violet"] };
	KPI_LOOK.dsa_agent = KPI_LOOK.agent;
	const QUEUE_ICON = { ready: "send", queries: "message", awaiting: "wallet", expiring: "alert", verify: "shield", redo: "redo",
		followups: "phone", new: "user-plus", waiting: "inbox", upload: "upload", approve: "percent", payouts: "landmark",
		settle: "coins", confirm: "wallet", invoice: "send", inv_approve: "file", clawback: "redo", overdue: "alert",
		received: "inbox", under: "shield", complete: "check" };

	const STATUS_TONE = {
		Draft: "grey", "Documents Pending": "amber", "Ready for Submission": "violet", Submitted: "blue", "Under Review": "blue",
		"Query Raised": "amber", "On Hold": "grey", Sanctioned: "teal", "Partially Disbursed": "emerald", Disbursed: "green",
		Paid: "green", "Partially Paid": "amber", "Pending Approval": "amber", Approved: "blue", Cancelled: "grey",
		New: "violet", Contacted: "blue", Interested: "teal", Qualified: "emerald", Converted: "green", "Not Interested": "grey", Lost: "rose",
		"Franchise Owned": "violet", "Franchise Operated": "teal", "DSA Owned": "blue",
		// documents
		Pending: "amber", Received: "violet", "Under Verification": "blue", Verified: "green", Rejected: "rose",
		"Resubmission Required": "rose",
		// money
		Calculated: "violet", Invoiced: "blue", Submitted: "blue", Confirmed: "green", Failed: "rose", Reversed: "grey",
		"Pending Reconciliation": "amber", Matched: "green", "Partially Matched": "amber", Disputed: "rose", Closed: "grey",
		"Partially Recovered": "amber", Recovered: "green", Waived: "grey", "Email Pending": "amber", Emailed: "green",
	};
	const tone = (s) => STATUS_TONE[s] || "grey";
	const pill = (s) => (s ? `<span class="fd-pill fd-t-${tone(s)}">${esc(__(s))}</span>` : "");

	const AVATAR_TONES = ["violet", "blue", "teal", "emerald", "amber", "rose"];
	function avatar(name) {
		const words = String(name || "?").replace(/\(.*?\)/g, "").trim().split(/\s+/);
		const initials = ((words[0] || "?")[0] + (words.length > 1 ? words[words.length - 1][0] : "")).toUpperCase();
		let h = 0;
		for (const ch of String(name)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
		return `<span class="fd-avatar fd-t-${AVATAR_TONES[h % AVATAR_TONES.length]}">${esc(initials)}</span>`;
	}
	function greeting() {
		const h = new Date().getHours();
		return h < 12 ? __("Good morning") : h < 17 ? __("Good afternoon") : __("Good evening");
	}

	const CONFIG = {
		partner: { title: "Franchise Partner Dashboard", accent: "partner", badge: "Franchise Partner",
			intro: "Your whole franchise at a glance: every branch, its loans, and the settlement you earn." },
		branch: { title: "Franchise Branch Dashboard", accent: "branch", badge: "Branch Manager",
			intro: "Today's work for your branch: files to submit, lender queries, payouts to record and documents to check." },
		agent: { title: "Franchise Agent Dashboard", accent: "agent", badge: "Franchise Agent",
			intro: "Your leads and files: who to call, what to upload and what to fix." },
		admin: { title: "DSA Admin Dashboard", accent: "admin", badge: "DSA Admin",
			intro: "The whole business at a glance: every branch and franchise, the loan pipeline, commission and payouts." },
		accounts: { title: "DSA Accounts Dashboard", accent: "admin", badge: "DSA Accounts", icon: "coins",
			intro: "The money side: disbursements to confirm, commission earned and received, lender invoices, payouts, clawbacks and franchise settlements." },
		verifier: { title: "Document Verifier Dashboard", accent: "agent", badge: "Document Verifier", icon: "shield",
			intro: "Documents waiting for you, the ones sent back, and files whose papers are all verified." },
		dsa_branch: { title: "DSA Branch Dashboard", accent: "branch", badge: "DSA Branch Manager", icon: "pin",
			intro: "Today's work for your branch: files to submit, lender queries, payouts to record, documents to check and the commission you earn." },
		dsa_agent: { title: "DSA Agent Dashboard", accent: "agent", badge: "DSA Agent", icon: "user-plus",
			intro: "Your leads and files: who to call, what to upload and what to fix." },
	};
	const LAYOUT = { partner: "partner", branch: "branch", agent: "agent", admin: "admin", accounts: "accounts",
		verifier: "verifier", dsa_branch: "branch", dsa_agent: "agent" };
	const is_agent = (view) => LAYOUT[view] === "agent";

	dsa_loan.FranchiseDashboard = class {
		constructor(wrapper, view) {
			this.view = view;
			this.cfg = CONFIG[view];
			this.period = localStorage.getItem(`fd-period-${view}`) || "this_month";
			this.scope = "mine";
			this.page = frappe.ui.make_app_page({ parent: wrapper, title: __(this.cfg.title), single_column: true });
			this.$body = $(`<div class="fd-app fd-${this.cfg.accent}"></div>`).appendTo(this.page.main);
			this.make_controls();
			this.$body.on("click", "[data-doctype][data-name]", (e) => {
				const el = e.currentTarget;
				frappe.set_route("Form", el.dataset.doctype, el.dataset.name);
			});
			this.$body.on("click", "[data-list]", (e) => {
				const route = JSON.parse(e.currentTarget.dataset.list);
				frappe.route_options = route.filters || {};
				frappe.set_route("List", route.doctype);
			});
			this.$body.on("click", "[data-scope]", (e) => {
				this.scope = e.currentTarget.dataset.scope;
				this.refresh();
			});
			this.$body.html(this.skeleton());
			this.refresh();
		}

		make_controls() {
			this.period_field = this.page.add_field({
				fieldtype: "Select", fieldname: "period", label: __("Period"), default: this.period,
				options: [
					{ value: "this_month", label: __("This Month") }, { value: "this_quarter", label: __("This Quarter") },
					{ value: "this_year", label: __("This Year") }, { value: "all", label: __("All Time") },
				],
				change: () => {
					this.period = this.period_field.get_value() || "this_month";
					localStorage.setItem(`fd-period-${this.view}`, this.period);
					this.refresh();
				},
			});
			this.page.set_secondary_action(__("Refresh"), () => this.refresh(), "refresh");
			const layout = LAYOUT[this.view];
			if (layout === "branch" || layout === "agent") {
				this.page.set_primary_action(__("New Lead"), () => frappe.new_doc("Loan Lead"), "add");
			}
			if (this.view === "accounts") {
				this.page.set_primary_action(__("New Payout Statement"), () => frappe.new_doc("Lender Payout Statement"), "add");
				[["New Commission Invoice", "Commission Invoice"], ["New Commission Clawback", "Commission Clawback"],
					["New Franchise Settlement", "Franchise Settlement"], ["New Commission Slab", "Commission Slab Structure"]]
					.forEach(([label, dt]) => this.page.add_menu_item(__(label), () => frappe.new_doc(dt)));
			}
			if (this.view === "verifier") {
				this.page.add_menu_item(__("All Document Checklists"), () => frappe.set_route("List", "Document Checklist"));
			}
			if (this.view === "admin") {
				this.page.set_primary_action(__("New Application"), () => frappe.new_doc("Loan Application"), "add");
				[["New Lead", "Loan Lead"], ["New Lender", "Lender"], ["New Loan Product", "Loan Product"],
					["New Commission Slab", "Commission Slab Structure"], ["New DSA Branch", "DSA Branch"]]
					.forEach(([label, dt]) => this.page.add_menu_item(__(label), () => frappe.new_doc(dt)));
			}
			if (is_agent(this.view)) {
				this.page.add_menu_item(__("New Loan Customer"), () => frappe.new_doc("Loan Customer"));
				this.page.add_menu_item(__("New Loan Application"), () => frappe.new_doc("Loan Application"));
			}
		}

		refresh() {
			this.$body.addClass("fd-loading");
			frappe.call({
				method: "dsa_loan.dsa_loan_portal.franchise_dashboard.get_dashboard",
				args: { view: this.view, period: this.period, scope: this.scope },
			}).then((r) => {
				const data = r.message;
				// an agent who has created nothing yet sees the whole branch instead of an empty page
				if (is_agent(this.view) && this.scope === "mine" && !data.head.has_own && !this.fell_back) {
					this.fell_back = true;
					this.scope = "branch";
					return this.refresh();
				}
				this.render(data);
			}).always(() => this.$body.removeClass("fd-loading"));
		}

		skeleton() {
			const block = (cls) => `<div class="fd-skel ${cls}"></div>`;
			return `${block("fd-skel-hero")}<div class="fd-kpis">${block("fd-skel-kpi").repeat(6)}</div>
				<div class="fd-grid fd-grid-2">${block("fd-skel-card").repeat(2)}</div>`;
		}

		render(d) {
			this.$body.html([this.header(d.head), this.kpis(d.kpis), this[LAYOUT[this.view]](d)].join(""));
		}

		header(h) {
			const range = h.from ? `${day(h.from)} – ${day(h.to)}` : __("All time");
			const role_icon = this.cfg.icon || { partner: "building", branch: "pin", agent: "user-plus", admin: "landmark" }[this.view];
			const badge = this.view === "admin" ? h.role : this.cfg.badge;
			const toggle = is_agent(this.view) ? `
				<div class="fd-toggle" role="group" aria-label="${__("Whose work")}">
					<button class="${h.scope === "mine" ? "fd-on" : ""}" data-scope="mine">${__("My work")}</button>
					<button class="${h.scope === "branch" ? "fd-on" : ""}" data-scope="branch">${__("Whole branch")}</button>
				</div>` : "";
			const chips = [
				...h.franchises.map((f) => `<span class="fd-chip">${icon("building")}${esc(f)}</span>`),
				...(h.branches.length ? h.branches.map((b) => `<span class="fd-chip">${icon("pin")}${esc(b)}</span>`)
					: [`<span class="fd-chip fd-chip-warn">${icon("alert")}${__("No branch given to you yet - ask the Administrator")}</span>`]),
			].join("");
			const notes = [];
			if (h.preview) notes.push(`<div class="fd-note fd-note-warn">${icon("alert")}<span>${__("Preview: you are not a {0}, so this shows every branch that role would cover, not one person's.", [__(h.role)])}</span></div>`);
			if (is_agent(this.view) && this.fell_back && h.scope === "branch") {
				notes.push(`<div class="fd-note">${icon("sparkle")}<span>${__("You have not created any leads or files yet, so this shows your whole branch. Use <b>New Lead</b> to start.")}</span></div>`);
			}
			return `
				<section class="fd-hero">
					<div class="fd-hero-main">
						<span class="fd-avatar fd-hero-icon">${icon(role_icon)}</span>
						<div class="fd-hero-text">
							<div class="fd-hero-top"><span class="fd-badge">${esc(__(badge))}</span>
								<span class="fd-range">${icon("calendar")}${esc(range)}</span></div>
							<h2>${greeting()}</h2>
							<p>${__(this.cfg.intro)}</p>
						</div>
						${toggle}
					</div>
					<div class="fd-chips">${chips}</div>
				</section>
				${notes.join("")}`;
		}

		kpis(kpis) {
			const look = KPI_LOOK[this.view] || {};
			return `<section class="fd-kpis">${kpis.map((k) => {
				const [ic, t] = look[k.key] || ["sparkle", "violet"];
				return `
				<div class="fd-kpi fd-t-${t} ${k.route ? "fd-click" : ""}" ${k.route ? `data-list='${esc(JSON.stringify(k.route))}' title="${__("Open the list")}"` : ""}>
					<div class="fd-kpi-top"><span class="fd-kpi-icon">${icon(ic)}</span>
						${k.route ? `<span class="fd-kpi-go">${icon("arrow")}</span>` : ""}</div>
					<div class="fd-kpi-value">${show(k)}</div>
					<div class="fd-kpi-label">${esc(k.label)}</div>
					${k.hint ? `<div class="fd-kpi-hint">${esc(k.hint)}</div>` : ""}
				</div>`;
			}).join("")}</section>`;
		}

		section(title, ic) {
			return `<h4 class="fd-section">${icon(ic)}<span>${esc(title)}</span></h4>`;
		}

		card(title, body, opts = {}) {
			const count = opts.count ? `<span class="fd-card-count">${esc(opts.count)}</span>` : "";
			return `<section class="fd-card ${opts.warn ? "fd-card-warn" : ""} ${opts.cls || ""}">
				<header class="fd-card-head"><span class="fd-card-icon">${icon(opts.icon || "sparkle")}</span>
					<h3>${esc(title)}</h3>${count}</header>
				<div class="fd-card-body">${body}</div></section>`;
		}

		empty(text, ic = "check") {
			return `<div class="fd-empty">${icon(ic)}<span>${esc(text)}</span></div>`;
		}

		bars(rows, opts = {}) {
			if (!rows || !rows.length) return this.empty(__("Nothing in this period."), "chart");
			const max = Math.max(...rows.map((r) => flt(r.value))) || 1;
			const total = rows.reduce((s, r) => s + flt(r.value), 0) || 1;
			return `<div class="fd-bars">${rows.map((r) => `
				<div class="fd-bar-row">
					<span class="fd-bar-label"><i class="fd-dot fd-t-${opts.tone ? tone(r.label) : "accent"}"></i>${esc(__(r.label))}</span>
					<span class="fd-bar"><i class="${opts.tone ? `fd-t-${tone(r.label)}` : ""}" style="width:${flt(r.value) > 0 ? Math.max(3, (flt(r.value) / max) * 100) : 0}%"></i></span>
					<span class="fd-bar-value">${opts.money ? money(r.value) : esc(r.value)}
						<small>${Math.round((flt(r.value) / total) * 100)}%</small></span>
				</div>`).join("")}</div>`;
		}

		items(items, empty) {
			if (!items || !items.length) return this.empty(empty);
			return `<ul class="fd-list">${items.map((i) => `
				<li data-doctype="${esc(i.doctype)}" data-name="${esc(i.name)}" tabindex="0">
					${avatar(i.title)}
					<div class="fd-li-main"><b>${esc(i.title)}</b><small>${esc(i.sub || i.name)}</small></div>
					<div class="fd-li-side">
						${i.status ? pill(i.status) : ""}
						${i.count ? `<span class="fd-count">${esc(i.count)}</span>` : ""}
						${i.date ? `<span class="fd-date ${i.overdue ? "fd-overdue" : ""}">${icon("calendar")}${esc(day(i.date))}</span>` : ""}
						${i.amount ? `<span class="fd-amt">${money(i.amount)}${i.amount_label ? `<small>${esc(i.amount_label)}</small>` : ""}</span>` : ""}
					</div>
				</li>`).join("")}</ul>`;
		}

		queues(queues) {
			return `<div class="fd-grid fd-grid-3">${queues.map((q) =>
				this.card(q.title, this.items(q.items, q.empty),
					{ icon: QUEUE_ICON[q.key], count: q.items.length || "", warn: q.warn && q.items.length })).join("")}</div>`;
		}

		table(head, rows) {
			if (!rows.length) return this.empty(__("Nothing to show."));
			return `<div class="fd-table-wrap"><table class="fd-table"><thead><tr>${head.map((c) => `<th class="${c[2] || ""}">${esc(c[0])}</th>`).join("")}</tr></thead>
				<tbody>${rows.map((r) => `<tr ${r.doctype ? `data-doctype="${esc(r.doctype)}" data-name="${esc(r.name)}"` : ""}>${head.map((c) =>
					`<td class="${c[2] || ""}">${c[1](r)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
		}

		who(title, sub) {
			return `<div class="fd-who">${avatar(title)}<div><b>${esc(title)}</b>${sub ? `<small>${esc(sub)}</small>` : ""}</div></div>`;
		}

		partner(d) {
			const branches = this.table([
				[__("Branch"), (r) => this.who(r.title, `${r.name}${r.manager ? " · " + r.manager : ""}`)],
				[__("Leads"), (r) => esc(r.leads), "fd-num"], [__("Applications"), (r) => esc(r.apps), "fd-num"],
				[__("Open files"), (r) => esc(r.open), "fd-num"], [__("Sanctioned"), (r) => money(r.sanctioned), "fd-num"],
				[__("Disbursed"), (r) => `<b>${money(r.disbursed)}</b>`, "fd-num"],
			], d.branches);
			return `
				${this.section(__("Branches"), "building")}
				${this.card(__("Your branches"), branches, { icon: "building", count: d.branches.length })}
				${this.section(__("Loans"), "chart")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Loan pipeline"), this.bars(d.pipeline, { tone: true }), { icon: "chart" })}
					${this.card(__("Disbursed by lender"), this.bars(d.lenders, { money: true }), { icon: "landmark" })}
				</div>
				${this.section(__("Your earnings"), "coins")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Disbursed by business channel"), this.bars(d.channels, { money: true, tone: true }) +
						`<div class="fd-foot">${icon("sparkle")}<span>${__("Your share of the commission: <b>60%</b> on Franchise Owned loans, <b>30%</b> on Franchise Operated loans, once the lender has paid.")}</span></div>`,
						{ icon: "branch" })}
					${this.card(__("Your settlements"), this.items(d.settlements, __("No settlement yet. It is made after the lender pays the commission.")),
						{ icon: "coins", count: d.settlements.length || "" })}
				</div>
				${this.card(__("Latest applications"), this.items(d.recent, __("No applications yet.")), { icon: "file", count: d.recent.length || "" })}`;
		}

		branch(d) {
			const team = this.table([
				[__("Agent"), (r) => this.who(r.title)], [__("Applications"), (r) => esc(r.apps), "fd-num"],
				[__("Open files"), (r) => esc(r.open), "fd-num"], [__("Disbursed"), (r) => `<b>${money(r.disbursed)}</b>`, "fd-num"],
			], d.team);
			return `
				${this.section(__("To do"), "inbox")}
				${this.queues(d.queues)}
				${this.section(__("How the branch is doing"), "trending")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Loan pipeline"), this.bars(d.pipeline, { tone: true }), { icon: "chart" })}
					${this.card(__("Team"), team, { icon: "users", count: d.team.length || "" })}
					${this.card(__("Latest disbursements"), this.items(d.disbursements, __("No disbursement yet.")), { icon: "wallet" })}
					${d.settlements ? this.card(__("Franchise settlements"), this.items(d.settlements, __("No settlement yet.")), { icon: "coins" })
						: this.card(__("Disbursed by lender"), this.bars(d.lenders, { money: true }), { icon: "landmark" })}
				</div>
				${d.commission_lenders ? `
				${this.section(__("Commission"), "percent")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Commission earned by lender"), this.bars(d.commission_lenders, { money: true }), { icon: "percent" })}
					<section class="fd-card"><div class="fd-card-body"><div class="fd-foot">${icon("sparkle")}<span>${__("Commission is created by itself when a disbursement is <b>Confirmed</b>, using the lender's commission slab. Accounts invoices the lender once the loan is fully disbursed.")}</span></div></div></section>
				</div>` : ""}`;
		}

		accounts(d) {
			const lenders = this.table([
				[__("Lender"), (r) => this.who(r.title, r.name)], [__("Applications"), (r) => esc(r.apps), "fd-num"],
				[__("Disbursed"), (r) => money(r.disbursed), "fd-num"], [__("Commission earned"), (r) => money(r.earned), "fd-num"],
				[__("Received"), (r) => money(r.received), "fd-num"], [__("Still due"), (r) => `<b>${money(r.due)}</b>`, "fd-num"],
			], d.lender_rows);
			const waiting = d.queues.reduce((n, q) => n + q.items.length, 0);
			return `
				${this.section(__("Needs attention") + (waiting ? ` · ${waiting}` : ""), "inbox")}
				${this.queues(d.queues)}
				${this.section(__("Commission"), "trending")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Commission earned - last 6 months"), this.bars(d.trend, { money: true }), { icon: "trending" })}
					${this.card(__("Commission by status"), this.bars(d.commission_status, { tone: true }), { icon: "chart" })}
				</div>
				${this.section(__("Lenders"), "landmark")}
				${this.card(__("Lender performance"), lenders, { icon: "landmark", count: d.lender_rows.length || "" })}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Commission earned by lender"), this.bars(d.commission_lenders, { money: true }), { icon: "percent" })}
					<section class="fd-card"><div class="fd-card-body"><div class="fd-foot">${icon("sparkle")}<span>${__("How money moves: a <b>Confirmed</b> disbursement creates the commission; the lender invoice goes out once the loan is fully disbursed; reconciling the lender's payout marks commission <b>Paid</b> and drafts the franchise settlement; an early closure creates a clawback and a credit note.")}</span></div></div></section>
				</div>`;
		}

		verifier(d) {
			return `
				${this.section(__("Your queue"), "inbox")}
				<div class="fd-grid fd-grid-2">${d.queues.map((q) =>
					this.card(q.title, this.items(q.items, q.empty),
						{ icon: QUEUE_ICON[q.key], count: q.items.length || "", warn: q.warn && q.items.length })).join("")}</div>
				${this.section(__("Overview"), "chart")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Documents by status"), this.bars(d.doc_status, { tone: true }), { icon: "file" })}
					${this.card(__("Waiting, by document"), this.bars(d.by_document), { icon: "shield" })}
					${this.card(__("Waiting, by branch"), this.bars(d.by_branch), { icon: "building" })}
					${this.card(__("Files by status"), this.bars(d.pipeline, { tone: true }), { icon: "chart" })}
				</div>`;
		}

		admin(d) {
			const branches = this.table([
				[__("Branch"), (r) => this.who(r.title, `${r.name} · ${r.kind}${r.manager ? " · " + r.manager : ""}`)],
				[__("Leads"), (r) => esc(r.leads), "fd-num"], [__("Applications"), (r) => esc(r.apps), "fd-num"],
				[__("Open files"), (r) => esc(r.open), "fd-num"], [__("Disbursed"), (r) => money(r.disbursed), "fd-num"],
				[__("Commission"), (r) => `<b>${money(r.commission)}</b>`, "fd-num"],
			], d.branches);
			const waiting = d.queues.reduce((n, q) => n + q.items.length, 0);
			return `
				${this.section(__("Needs attention") + (waiting ? ` · ${waiting}` : ""), "inbox")}
				${this.queues(d.queues)}
				${this.section(__("Business"), "trending")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Disbursed - last 6 months"), this.bars(d.trend, { money: true }), { icon: "trending" })}
					${this.card(__("Loan pipeline"), this.bars(d.pipeline, { tone: true }), { icon: "chart" })}
				</div>
				${this.section(__("Branches"), "building")}
				${this.card(__("Every branch"), branches, { icon: "building", count: d.branches.length })}
				${this.section(__("Lenders and channels"), "landmark")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Disbursed by lender"), this.bars(d.lenders, { money: true }), { icon: "landmark" })}
					${this.card(__("Commission earned by lender"), this.bars(d.commission_lenders, { money: true }), { icon: "percent" })}
					${this.card(__("Disbursed by business channel"), this.bars(d.channels, { money: true, tone: true }) +
						`<div class="fd-foot">${icon("sparkle")}<span>${__("Franchises get <b>30%</b> (Franchise Operated) or <b>60%</b> (Franchise Owned) of the commission the lender pays; the DSA keeps the rest.")}</span></div>`,
						{ icon: "branch" })}
					${this.card(__("Latest applications"), this.items(d.recent, __("No applications yet.")), { icon: "file", count: d.recent.length || "" })}
				</div>`;
		}

		agent(d) {
			return `
				${this.section(__("Today"), "inbox")}
				${this.queues(d.queues)}
				${this.section(__("Progress"), "trending")}
				<div class="fd-grid fd-grid-2">
					${this.card(__("Files by status"), this.bars(d.pipeline, { tone: true }), { icon: "file" })}
					${this.card(__("Leads by status"), this.bars(d.leads, { tone: true }), { icon: "users" })}
				</div>`;
		}
	};
})();
