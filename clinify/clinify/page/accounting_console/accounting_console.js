frappe.pages["accounting-console"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        single_column: false
    });

    page.set_title(__("Accounting Console"));

    const sidebarItems = [
        { label: "Home", route: "home", icon: "home" },
        { label: "Reception", route: "reception-dashboard", icon: "users" },
        { label: "Doctor", route: "doctor", icon: "user" },
        { label: "Accounting", route: "accounting", icon: "accounting" },
        { label: "Accounting Console", route: "accounting-console", icon: "money" },
        { label: "Billing", route: "billing", icon: "money" },
        { label: "Laboratory", route: "laboratory", icon: "lab" },
        { label: "Pharmacy", route: "pharmacy", icon: "medicine" },
        { label: "Reports", route: "reports", icon: "file" },
        { label: "Administration", route: "administration", icon: "setting" },
        { label: "Settings", route: "settings", icon: "setting" },
        { label: "Users", route: "users", icon: "users" },
        { label: "Healthcare", route: "healthcare", icon: "hospital" }
    ];

    if (!document.getElementById("clinify-accounting-console-style")) {
        const style = document.createElement("style");
        style.id = "clinify-accounting-console-style";
        style.textContent = `
            .layout-side-section:has(.clinify-accounting-console-sidebar) {
                padding: 0 !important;
                margin: 0 !important;
                background: #1265d8;
                min-height: calc(100vh - var(--navbar-height));
            }
            .clinify-accounting-console-sidebar {
                width: 100%;
                min-height: calc(100vh - var(--navbar-height));
                padding: .35rem 0 1rem;
                background: #1265d8;
                box-sizing: border-box;
            }
            .clinify-accounting-console-sidebar-item {
                display: flex;
                align-items: center;
                width: calc(100% - 10px);
                min-height: 42px;
                margin: 2px 5px;
                padding: .55rem .9rem;
                border: 0;
                border-radius: 8px;
                background: transparent;
                color: #fff;
                font-family: inherit;
                font-size: .9rem;
                font-weight: 600;
                line-height: 1.2;
                text-align: left;
                cursor: pointer;
            }
            .clinify-accounting-console-sidebar-item:hover,
            .clinify-accounting-console-sidebar-item.active {
                background: rgba(255, 255, 255, .18);
                color: #fff;
            }
            .clinify-accounting-console-sidebar-icon {
                display: flex;
                align-items: center;
                justify-content: center;
                width: 24px;
                min-width: 24px;
                margin-right: .55rem;
            }
            .clinify-accounting-console-sidebar-icon svg {
                width: 18px;
                height: 18px;
            }
            .clinify-accounting-console-sidebar-label {
                flex: 1;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
            }
            .layout-side-section:has(.clinify-accounting-console-sidebar) + .layout-main-section-wrapper {
                padding-left: .75rem;
            }
            .accounting-console {
                --ac-ink: #182230;
                --ac-muted: #667085;
                --ac-line: #e8edf3;
                --ac-blue: #246bfd;
                color: var(--ac-ink);
                padding: 4px 4px 28px;
            }
            .accounting-console .ac-heading {
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                gap: 24px;
                margin: 8px 0 22px;
            }
            .accounting-console .ac-title {
                margin: 0 0 6px;
                font-size: 25px;
                font-weight: 700;
                letter-spacing: -.45px;
            }
            .accounting-console .ac-subtitle {
                margin: 0;
                color: var(--ac-muted);
                font-size: 13px;
            }
            .accounting-console .ac-actions {
                display: flex;
                flex-wrap: wrap;
                justify-content: flex-end;
                gap: 8px;
            }
            .accounting-console .ac-actions .btn {
                min-height: 36px;
                border-radius: 7px;
                font-weight: 600;
            }
            .accounting-console .ac-card {
                height: 100%;
                border: 1px solid var(--ac-line);
                border-radius: 11px;
                background: #fff;
                box-shadow: 0 2px 8px rgba(16, 24, 40, .035);
            }
            .accounting-console .ac-kpi {
                display: flex;
                align-items: center;
                justify-content: space-between;
                min-height: 112px;
                padding: 18px 20px;
            }
            .accounting-console .ac-summary-filter {
                color: inherit;
                text-align: left;
                cursor: pointer;
                transition: border-color .15s ease, box-shadow .15s ease;
            }
            .accounting-console .ac-summary-filter:hover {
                border-color: #9ab9fa;
            }
            .accounting-console .ac-summary-filter:focus-visible {
                outline: 2px solid #246bfd;
                outline-offset: 2px;
            }
            .accounting-console .ac-summary-filter.active {
                border-color: #246bfd;
                box-shadow: 0 0 0 2px rgba(36, 107, 253, .16);
            }
            .accounting-console .ac-kpi-filter {
                width: 100%;
                background: #fff;
                font: inherit;
            }
            .accounting-console .ac-kpi-label {
                margin-bottom: 11px;
                color: var(--ac-muted);
                font-size: 12px;
                font-weight: 600;
            }
            .accounting-console .ac-kpi-value {
                font-size: 23px;
                font-weight: 700;
                letter-spacing: -.3px;
                line-height: 1.2;
            }
            .accounting-console .ac-kpi-note {
                margin-top: 7px;
                color: var(--ac-muted);
                font-size: 11px;
            }
            .accounting-console .ac-kpi-icon {
                display: grid;
                place-items: center;
                width: 43px;
                height: 43px;
                border-radius: 12px;
                font-size: 19px;
                font-weight: 700;
            }
            .accounting-console .ac-kpi-icon.income { color: #15946a; background: #e9f8f1; }
            .accounting-console .ac-kpi-icon.expense { color: #df5c56; background: #fff0ef; }
            .accounting-console .ac-kpi-icon.balance { color: #4268e8; background: #eef2ff; }
            .accounting-console .ac-kpi-icon.due { color: #d48a15; background: #fff6e5; }
            .accounting-console .ac-panel {
                margin-top: 18px;
                padding: 18px 20px;
            }
            .accounting-console .ac-panel-heading {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                margin-bottom: 16px;
            }
            .accounting-console .ac-panel-title {
                margin: 0;
                font-size: 15px;
                font-weight: 700;
            }
            .accounting-console .ac-category-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 18px;
            }
            .accounting-console .ac-summary-panel {
                border-color: #d8e5ff;
                background: linear-gradient(115deg, #f6f9ff 0%, #fff 60%);
            }
            .accounting-console .ac-summary-panel .ac-panel-title {
                color: #1d4ed8;
            }
            .accounting-console .ac-summary-tag {
                display: inline-flex;
                align-items: center;
                padding: 5px 9px;
                border: 1px solid #d8e5ff;
                border-radius: 20px;
                background: #fff;
                color: #4268c5;
                font-size: 10px;
                font-weight: 600;
            }
            .accounting-console .ac-category-grid > .ac-category-filter {
                width: 100%;
                padding: 13px 14px;
                border: 1px solid #e5ecf7;
                border-radius: 9px;
                background: rgba(255, 255, 255, .9);
                font: inherit;
            }
            .accounting-console .ac-category-name {
                display: flex;
                justify-content: space-between;
                gap: 10px;
                margin-bottom: 9px;
                font-size: 12px;
                font-weight: 600;
            }
            .accounting-console .ac-category-amount {
                color: #344054;
                font-weight: 700;
                white-space: nowrap;
            }
            .accounting-console .ac-progress {
                height: 7px;
                overflow: hidden;
                border-radius: 10px;
                background: #eef1f5;
            }
            .accounting-console .ac-progress > span {
                display: block;
                height: 100%;
                border-radius: inherit;
                background: var(--ac-blue);
            }
            .accounting-console .ac-filters {
                display: grid;
                grid-template-columns: repeat(6, minmax(0, 1fr));
                gap: 10px;
                align-items: end;
            }
            .accounting-console .ac-filter label {
                display: block;
                margin-bottom: 5px;
                color: #475467;
                font-size: 11px;
                font-weight: 600;
            }
            .accounting-console .ac-filter .form-control {
                height: 35px;
                border-color: #e1e6ed;
                border-radius: 7px;
                font-size: 12px;
            }
            .accounting-console .ac-filter-toolbar {
                display: flex;
                align-items: end;
                justify-content: space-between;
                gap: 14px;
                margin-top: 12px;
            }
            .accounting-console .ac-search-filter {
                width: min(390px, 42%);
            }
            .accounting-console .ac-filter-actions {
                display: flex;
                align-items: center;
                gap: 8px;
            }
            .accounting-console .ac-filter-actions .btn {
                height: 35px;
                border-radius: 7px;
                font-size: 11px;
                font-weight: 600;
            }
            .accounting-console .ac-table-wrap {
                overflow-x: auto;
                border: 1px solid var(--ac-line);
                border-radius: 9px;
                scrollbar-color: #c7d2e2 #f5f7fa;
            }
            .accounting-console .ac-table {
                width: 100%;
                min-width: 1160px;
                margin: 0;
                table-layout: fixed;
                border-collapse: separate;
                border-spacing: 0;
            }
            .accounting-console .ac-table th {
                padding: 10px 9px;
                border-bottom: 1px solid var(--ac-line);
                background: #f8fafc;
                color: #667085;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: .35px;
                text-transform: uppercase;
                white-space: nowrap;
            }
            .accounting-console .ac-table th:nth-child(1),
            .accounting-console .ac-table td:nth-child(1) { width: 9%; }
            .accounting-console .ac-table th:nth-child(2),
            .accounting-console .ac-table td:nth-child(2) { width: 14%; }
            .accounting-console .ac-table th:nth-child(3),
            .accounting-console .ac-table td:nth-child(3) { width: 7%; }
            .accounting-console .ac-table th:nth-child(4),
            .accounting-console .ac-table td:nth-child(4) { width: 9%; }
            .accounting-console .ac-table th:nth-child(5),
            .accounting-console .ac-table td:nth-child(5) { width: 11%; }
            .accounting-console .ac-table th:nth-child(6),
            .accounting-console .ac-table td:nth-child(6) { width: 13%; }
            .accounting-console .ac-table th:nth-child(7),
            .accounting-console .ac-table td:nth-child(7) { width: 12%; }
            .accounting-console .ac-table th:nth-child(8),
            .accounting-console .ac-table td:nth-child(8) { width: 9%; }
            .accounting-console .ac-table th:nth-child(9),
            .accounting-console .ac-table td:nth-child(9) { width: 10%; }
            .accounting-console .ac-table th:nth-child(10),
            .accounting-console .ac-table td:nth-child(10) { width: 6%; }
            .accounting-console .ac-table td {
                overflow: hidden;
                padding: 9px;
                border-bottom: 1px solid #eff2f5;
                color: #344054;
                font-size: 12px;
                vertical-align: middle;
                white-space: nowrap;
                text-overflow: ellipsis;
            }
            .accounting-console .ac-table tr:last-child td { border-bottom: 0; }
            .accounting-console .ac-description {
                display: block;
                overflow: hidden;
                color: var(--ac-ink);
                font-weight: 600;
                text-overflow: ellipsis;
            }
            .accounting-console .ac-subtext {
                display: block;
                overflow: hidden;
                margin-top: 3px;
                color: #98a2b3;
                font-size: 10px;
                text-overflow: ellipsis;
            }
            .accounting-console .ac-type {
                display: inline-block;
                padding: 4px 8px;
                border-radius: 20px;
                font-size: 10px;
                font-weight: 700;
            }
            .accounting-console .ac-type.income { color: #14805e; background: #e8f7f0; }
            .accounting-console .ac-type.expense { color: #c34e49; background: #fff0ef; }
            .accounting-console .ac-positive { color: #16845f !important; font-weight: 700; white-space: nowrap; }
            .accounting-console .ac-negative { color: #d1524c !important; font-weight: 700; white-space: nowrap; }
            .accounting-console .ac-table td[data-column="amount"],
            .accounting-console .ac-table td[data-column="balance"],
            .accounting-console .ac-table th[data-column="amount"],
            .accounting-console .ac-table th[data-column="balance"] {
                text-align: right;
            }
            .accounting-console .ac-table td[data-column="action"] {
                position: sticky;
                right: 0;
                z-index: 1;
                background: #fff;
                box-shadow: -5px 0 8px -7px rgba(16, 24, 40, .4);
                text-align: center;
            }
            .accounting-console .ac-table th[data-column="action"] {
                position: sticky;
                right: 0;
                z-index: 2;
                background: #f8fafc;
                box-shadow: -5px 0 8px -7px rgba(16, 24, 40, .4);
                text-align: center;
            }
            .accounting-console .ac-view {
                min-width: 46px;
                padding: 4px 7px;
                border-radius: 6px;
                font-size: 10px;
            }
            .accounting-console .ac-empty {
                padding: 32px 12px !important;
                color: var(--ac-muted) !important;
                text-align: center;
            }
            .accounting-console .ac-table-footer {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 12px;
                padding-top: 14px;
                color: var(--ac-muted);
                font-size: 11px;
            }
            .accounting-console .ac-column-menu {
                position: relative;
            }
            .accounting-console .ac-column-menu > summary {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                padding: 8px 10px;
                border: 1px solid #e1e6ed;
                border-radius: 7px;
                color: #475467;
                cursor: pointer;
                font-size: 11px;
                font-weight: 600;
                list-style: none;
                white-space: nowrap;
            }
            .accounting-console .ac-column-options {
                position: absolute;
                z-index: 4;
                top: 39px;
                right: 0;
                display: grid;
                gap: 8px;
                min-width: 170px;
                padding: 12px;
                border: 1px solid var(--ac-line);
                border-radius: 8px;
                background: #fff;
                box-shadow: 0 8px 24px rgba(16, 24, 40, .12);
            }
            .accounting-console .ac-column-options label {
                display: flex;
                align-items: center;
                gap: 8px;
                color: #475467;
                font-size: 11px;
                font-weight: 500;
            }
            @media (max-width: 1100px) {
                .accounting-console .ac-filters { grid-template-columns: repeat(3, minmax(0, 1fr)); }
            }
            @media (max-width: 767px) {
                .clinify-accounting-console-sidebar { min-height: auto; }
                .accounting-console .ac-heading { flex-direction: column; }
                .accounting-console .ac-actions { justify-content: flex-start; }
                .accounting-console .ac-category-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
                .accounting-console .ac-filters { grid-template-columns: repeat(2, minmax(0, 1fr)); }
                .accounting-console .ac-table-footer { align-items: flex-start; flex-direction: column; }
                .accounting-console .ac-filter-toolbar { align-items: stretch; flex-direction: column; }
                .accounting-console .ac-search-filter { width: 100%; }
                .accounting-console .ac-filter-actions { justify-content: space-between; }
            }
        `;
        document.head.appendChild(style);
    }

    page.sidebar.html(`
        <div class="clinify-accounting-console-sidebar">
            ${sidebarItems.map((item) => `
                <button type="button"
                    class="clinify-accounting-console-sidebar-item ${item.route === "accounting-console" ? "active" : ""}"
                    data-route="${item.route}" title="${__(item.label)}">
                    <span class="clinify-accounting-console-sidebar-icon">${frappe.utils.icon(item.icon, "sm")}</span>
                    <span class="clinify-accounting-console-sidebar-label">${__(item.label)}</span>
                </button>
            `).join("")}
        </div>
    `);

    page.sidebar.find(".clinify-accounting-console-sidebar-item").on("click", function () {
        frappe.set_route($(this).data("route"));
    });

    $(page.body).html(`
        <div class="accounting-console">
            <header class="ac-heading">
                <div>
                    <h1 class="ac-title">${__("Account Console")}</h1>
                    <p class="ac-subtitle">${__("Track clinic income, expenses and account transactions")}</p>
                </div>
                <div class="ac-actions">
                    <button class="btn btn-primary" data-action="add">${__("Add Transaction")}</button>
                    <button class="btn btn-default" data-action="transfer">${__("Account Transfer")}</button>
                    <button class="btn btn-default" data-action="reports">${__("Reports")}</button>
                </div>
            </header>

            <section class="row">
                <div class="col-md-3 col-sm-6 mb-3"><button type="button" class="ac-card ac-kpi ac-summary-filter ac-kpi-filter" id="ac-income-filter" aria-pressed="false">
                    <div><div class="ac-kpi-label">${__("TOTAL INCOME")}</div><div class="ac-kpi-value" id="ac-income">—</div><div class="ac-kpi-note">${__("Submitted sales invoices")}</div></div>
                    <span class="ac-kpi-icon income">↗</span>
                </button></div>
                <div class="col-md-3 col-sm-6 mb-3"><button type="button" class="ac-card ac-kpi ac-summary-filter ac-kpi-filter" id="ac-expense-filter" aria-pressed="false">
                    <div><div class="ac-kpi-label">${__("TOTAL EXPENSES")}</div><div class="ac-kpi-value" id="ac-expenses">—</div><div class="ac-kpi-note">${__("Submitted purchase invoices")}</div></div>
                    <span class="ac-kpi-icon expense">↘</span>
                </button></div>
                <div class="col-md-3 col-sm-6 mb-3"><div class="ac-card ac-kpi">
                    <div><div class="ac-kpi-label">${__("NET BALANCE")}</div><div class="ac-kpi-value" id="ac-net">—</div><div class="ac-kpi-note">${__("Income less expenses")}</div></div>
                    <span class="ac-kpi-icon balance">⌁</span>
                </div></div>
                <div class="col-md-3 col-sm-6 mb-3"><div class="ac-card ac-kpi">
                    <div><div class="ac-kpi-label">${__("PENDING / DUE")}</div><div class="ac-kpi-value" id="ac-due">—</div><div class="ac-kpi-note">${__("Outstanding invoice balance")}</div></div>
                    <span class="ac-kpi-icon due">◷</span>
                </div></div>
            </section>

            <section class="ac-card ac-panel ac-summary-panel">
                <div class="ac-panel-heading">
                    <h2 class="ac-panel-title">${__("Category Summary")}</h2>
                    <div class="d-flex align-items-center gap-2">
                        <span class="ac-summary-tag">${__("Consolidated overview")}</span>
                        <span class="text-muted small" id="ac-category-caption"></span>
                        <button type="button" class="btn btn-default btn-xs" id="ac-clear">${__("Reset / All Transactions")}</button>
                    </div>
                </div>
                <div class="ac-category-grid" id="ac-category-summary"></div>
            </section>

            <section class="ac-card ac-panel">
                <div class="ac-panel-heading">
                    <h2 class="ac-panel-title">${__("Transactions")}</h2>
                </div>
                <div class="ac-filters">
                    <div class="ac-filter"><label for="ac-from">${__("From")}</label><input id="ac-from" class="form-control" type="date"></div>
                    <div class="ac-filter"><label for="ac-to">${__("To")}</label><input id="ac-to" class="form-control" type="date"></div>
                    <div class="ac-filter"><label for="ac-type">${__("Transaction Type")}</label><select id="ac-type" class="form-control"><option value="">${__("All types")}</option><option>Income</option><option>Expense</option></select></div>
                    <div class="ac-filter"><label for="ac-category">${__("Category")}</label><select id="ac-category" class="form-control"><option value="">${__("All categories")}</option></select></div>
                    <div class="ac-filter"><label for="ac-subcategory">${__("Subcategory")}</label><select id="ac-subcategory" class="form-control"><option value="">${__("All subcategories")}</option></select></div>
                    <div class="ac-filter"><label for="ac-account">${__("Account / Payment Mode")}</label><select id="ac-account" class="form-control"><option value="">${__("All accounts")}</option></select></div>
                </div>
                <div class="ac-filter-toolbar mb-3">
                    <div class="ac-filter ac-search-filter">
                        <label for="ac-search">${__("Search")}</label>
                        <input id="ac-search" class="form-control" type="search" placeholder="${__("Description or reference")}">
                    </div>
                    <div class="ac-filter-actions">
                        <details class="ac-column-menu">
                            <summary>${__("Toggle Columns")} <span>☷</span></summary>
                            <div class="ac-column-options" id="ac-column-options"></div>
                        </details>
                    </div>
                </div>
                <div class="ac-table-wrap">
                    <table class="ac-table">
                        <thead><tr id="ac-table-head"></tr></thead>
                        <tbody id="ac-table-body"><tr><td class="ac-empty" colspan="10">${__("Loading transactions...")}</td></tr></tbody>
                    </table>
                </div>
                <div class="ac-table-footer">
                    <span id="ac-results"></span>
                    <div class="d-flex align-items-center gap-2">
                        <select id="ac-page-size" class="form-control input-sm" style="width:auto;height:30px">
                            <option value="10">10 ${__("rows")}</option><option value="25">25 ${__("rows")}</option><option value="50">50 ${__("rows")}</option>
                        </select>
                        <button type="button" class="btn btn-default btn-xs" id="ac-prev">${__("Previous")}</button>
                        <span id="ac-page-label"></span>
                        <button type="button" class="btn btn-default btn-xs" id="ac-next">${__("Next")}</button>
                    </div>
                </div>
            </section>
        </div>
    `);

    const columns = [
        ["date", __("Date")],
        ["description", __("Description")],
        ["type", __("Type")],
        ["category", __("Category")],
        ["subcategory", __("Subcategory")],
        ["reference", __("Patient / Reference")],
        ["account", __("Account / Mode")],
        ["amount", __("Amount")],
        ["balance", __("Running Balance")],
        ["action", __("Action")]
    ];
    const state = { all: [], filtered: [], page: 1, pageSize: 10, currency: null };
    const today = frappe.datetime.get_today();
    const defaultFrom = frappe.datetime.year_start();
    $("#ac-from").val(defaultFrom);
    $("#ac-to").val(today);

    function escapeHtml(value) {
        return frappe.utils.escape_html(String(value == null ? "" : value));
    }

    function formatMoney(value, currency) {
        return frappe.format(value || 0, { fieldtype: "Currency", options: currency || state.currency });
    }

    function uniqueValues(key) {
        return [...new Set(state.all.flatMap((row) => {
            if (key === "category") return row.categories || [row.category];
            if (key === "subcategory") return row.subcategories || [row.subcategory];
            return [row.account];
        }).filter(Boolean))].sort((a, b) => a.localeCompare(b));
    }

    function fillSelect(selector, values, firstOption) {
        const current = $(selector).val();
        $(selector).html(`<option value="">${firstOption}</option>${values.map((value) =>
            `<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`
        ).join("")}`);
        if (values.includes(current)) $(selector).val(current);
    }

    function applyFilters() {
        const type = $("#ac-type").val();
        const category = $("#ac-category").val();
        const subcategory = $("#ac-subcategory").val();
        const account = $("#ac-account").val();
        const search = ($("#ac-search").val() || "").trim().toLowerCase();
        const from = $("#ac-from").val();
        const to = $("#ac-to").val();

        state.filtered = state.all.filter((row) => {
            const haystack = [row.description, row.reference, row.name, row.category, row.subcategory, row.account]
                .filter(Boolean).join(" ").toLowerCase();
            return (!type || row.type === type) &&
                (!category || (row.categories || [row.category]).includes(category)) &&
                (!subcategory || (row.subcategories || [row.subcategory]).includes(subcategory)) &&
                (!account || row.account === account) &&
                (!search || haystack.includes(search)) &&
                (!from || row.date >= from) &&
                (!to || row.date <= to);
        }).sort((a, b) => b.date.localeCompare(a.date) || b.name.localeCompare(a.name));

        state.page = 1;
        render();
    }

    function renderCategories() {
        const totals = new Map();
        state.filtered.forEach((row) => {
            (row.category_breakdown || [{ category: row.category, amount: row.amount }]).forEach((part) => {
                const current = totals.get(part.category) || 0;
                totals.set(part.category, current + Math.abs(Number(part.amount || 0)));
            });
        });
        const categories = [...totals.entries()].sort((a, b) => b[1] - a[1]).slice(0, 4);
        const max = Math.max(...categories.map(([, amount]) => amount), 1);
        $("#ac-category-caption").text(__("{0} categories", [categories.length]));
        $("#ac-category-summary").html(categories.length ? categories.map(([name, amount]) => `
            <button type="button" class="ac-summary-filter ac-category-filter ${$("#ac-category").val() === name ? "active" : ""}"
                data-summary-category="${escapeHtml(name)}" aria-pressed="${$("#ac-category").val() === name}">
                <div class="ac-category-name"><span>${escapeHtml(name)}</span><span class="ac-category-amount">${formatMoney(amount)}</span></div>
                <div class="ac-progress"><span style="width:${Math.max(3, amount / max * 100)}%"></span></div>
            </button>
        `).join("") : `<div class="text-muted small">${__("No categorized transactions for this selection.")}</div>`);
    }

    function renderTable() {
        $("#ac-table-head").html(columns.map(([key, label]) =>
            `<th data-column="${key}">${label}</th>`
        ).join(""));

        const start = (state.page - 1) * state.pageSize;
        const pageRows = state.filtered.slice(start, start + state.pageSize);
        let balance = 0;
        state.filtered.slice().reverse().forEach((row) => {
            balance += row.type === "Income" ? Number(row.amount || 0) : -Number(row.amount || 0);
            row.running_balance = balance;
        });

        $("#ac-table-body").html(pageRows.length ? pageRows.map((row) => `
            <tr>
                <td data-column="date">${escapeHtml(frappe.datetime.str_to_user(row.date))}</td>
                <td data-column="description"><span class="ac-description">${escapeHtml(row.description)}</span><span class="ac-subtext">${escapeHtml(row.doctype)} · ${escapeHtml(row.name)}</span></td>
                <td data-column="type"><span class="ac-type ${row.type.toLowerCase()}">${escapeHtml(row.type)}</span></td>
                <td data-column="category">${escapeHtml(row.category)}</td>
                <td data-column="subcategory">${escapeHtml(row.subcategory)}</td>
                <td data-column="reference">${escapeHtml(row.reference)}</td>
                <td data-column="account">${escapeHtml(row.account)}</td>
                <td data-column="amount" class="${row.amount < 0 ? "ac-negative" : row.type === "Income" ? "ac-positive" : "ac-negative"}">${formatMoney(row.amount, row.currency)}</td>
                <td data-column="balance">${formatMoney(row.running_balance, row.currency)}</td>
                <td data-column="action"><button class="btn btn-default btn-xs ac-view" data-doctype="${escapeHtml(row.doctype)}" data-name="${escapeHtml(row.name)}">${__("View")}</button></td>
            </tr>
        `).join("") : `<tr><td class="ac-empty" colspan="10">${__("No transactions match these filters.")}</td></tr>`);

        const totalPages = Math.max(1, Math.ceil(state.filtered.length / state.pageSize));
        $("#ac-results").text(__("Showing {0}–{1} of {2} transactions", [
            state.filtered.length ? start + 1 : 0,
            Math.min(start + state.pageSize, state.filtered.length),
            state.filtered.length
        ]));
        $("#ac-page-label").text(__("Page {0} of {1}", [state.page, totalPages]));
        $("#ac-prev").prop("disabled", state.page <= 1);
        $("#ac-next").prop("disabled", state.page >= totalPages);
        $("#ac-table-head, #ac-table-body").find("[data-column]").each(function () {
            $(this).toggle(state.visibleColumns[$(this).data("column")] !== false);
        });
    }

    function renderKpis() {
        let income = 0;
        let expenses = 0;
        let due = 0;
        state.filtered.forEach((row) => {
            if (row.type === "Income") income += Number(row.amount || 0);
            else expenses += Number(row.amount || 0);
            due += Number(row.outstanding || 0);
        });
        $("#ac-income").html(formatMoney(income));
        $("#ac-expenses").html(formatMoney(expenses));
        $("#ac-net").html(formatMoney(income - expenses));
        $("#ac-due").html(formatMoney(due));
        const type = $("#ac-type").val();
        $("#ac-income-filter")
            .toggleClass("active", type === "Income")
            .attr("aria-pressed", type === "Income");
        $("#ac-expense-filter")
            .toggleClass("active", type === "Expense")
            .attr("aria-pressed", type === "Expense");
    }

    state.visibleColumns = Object.fromEntries(columns.map(([key]) => [key, true]));
    $("#ac-column-options").html(columns.map(([key, label]) => `
        <label><input type="checkbox" data-column-toggle="${key}" checked> ${label}</label>
    `).join(""));

    function render() {
        renderKpis();
        renderCategories();
        renderTable();
    }

    function loadTransactions() {
        $("#ac-table-body").html(`<tr><td class="ac-empty" colspan="10">${__("Loading transactions...")}</td></tr>`);
        frappe.call({
            method: "clinify.accounting_console.get_accounting_console_data",
            args: { filters: { from_date: $("#ac-from").val(), to_date: $("#ac-to").val() } }
        }).then((response) => {
            if (!response.message) {
                $("#ac-table-body").html(`<tr><td class="ac-empty" colspan="10">${__("The transaction data could not be loaded.")}</td></tr>`);
                return;
            }
            state.all = response.message.transactions || [];
            state.currency = response.message.currency || null;
            fillSelect("#ac-category", uniqueValues("category"), __("All categories"));
            fillSelect("#ac-subcategory", uniqueValues("subcategory"), __("All subcategories"));
            fillSelect("#ac-account", uniqueValues("account"), __("All accounts"));
            applyFilters();
        }).catch(() => {
            $("#ac-table-body").html(`<tr><td class="ac-empty" colspan="10">${__("Unable to load accounting transactions. Check your access and try again.")}</td></tr>`);
        });
    }

    $(page.body).on("change", "#ac-from, #ac-to", loadTransactions);
    $(page.body).on("change", "#ac-type, #ac-category, #ac-subcategory, #ac-account", applyFilters);
    $(page.body).on("input", "#ac-search", applyFilters);
    $(page.body).on("click", "#ac-income-filter", function () {
        $("#ac-type").val("Income");
        applyFilters();
    });
    $(page.body).on("click", "#ac-expense-filter", function () {
        $("#ac-type").val("Expense");
        applyFilters();
    });
    $(page.body).on("click", "[data-summary-category]", function () {
        $("#ac-category").val($(this).attr("data-summary-category"));
        applyFilters();
    });
    $(page.body).on("click", "#ac-clear", function () {
        $("#ac-from").val(defaultFrom);
        $("#ac-to").val(today);
        $("#ac-type, #ac-category, #ac-subcategory, #ac-account").val("");
        $("#ac-search").val("");
        loadTransactions();
    });
    $(page.body).on("change", "#ac-page-size", function () {
        state.pageSize = Number(this.value);
        state.page = 1;
        renderTable();
    });
    $(page.body).on("click", "#ac-prev", function () {
        state.page = Math.max(1, state.page - 1);
        renderTable();
    });
    $(page.body).on("click", "#ac-next", function () {
        state.page = Math.min(Math.ceil(state.filtered.length / state.pageSize), state.page + 1);
        renderTable();
    });
    $(page.body).on("change", "[data-column-toggle]", function () {
        state.visibleColumns[$(this).data("columnToggle")] = this.checked;
        renderTable();
    });
    $(page.body).on("click", ".ac-view", function () {
        frappe.set_route("Form", $(this).data("doctype"), $(this).data("name"));
    });
    $(page.body).on("click", "[data-action='add']", function () {
        frappe.set_route("List", "Sales Invoice");
    });
    $(page.body).on("click", "[data-action='transfer']", function () {
        frappe.set_route("List", "Payment Entry");
    });
    $(page.body).on("click", "[data-action='reports']", function () {
        frappe.set_route("query-report", "General Ledger");
    });

    loadTransactions();
};
