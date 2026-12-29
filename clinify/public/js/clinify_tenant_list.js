const TENANT_COLUMN_OPTIONS = [
    { fieldname: "admin_user", label: __("Admin/User") },
    { fieldname: "plan", label: __("Plan") },
    { fieldname: "subscription_end_date", label: __("Valid Until") },
    { fieldname: "tenant_storage", label: __("Storage") },
    { fieldname: "tenant_last_login", label: __("Last Login") },
    { fieldname: "tenant_last_activity", label: __("Last Activity") },
    { fieldname: "tenant_usage_status", label: __("Status") },
    { fieldname: "days_remaining", label: __("Days Left") },
    { fieldname: "clinic_status", label: __("Clinic Status") },
];

const DEFAULT_TENANT_COLUMNS = [
    "plan",
    "admin_user",
    "tenant_storage",
    "tenant_last_activity",
];

const TENANT_COLUMNS_STORAGE_KEY = "clinify.tenant_list.columns";

const normalize_tenant_columns = (columns) =>
    TENANT_COLUMN_OPTIONS
        .map(({ fieldname }) => fieldname)
        .filter((fieldname) => columns.includes(fieldname));

const TENANT_COLUMN_ORDER = [
    "plan",
    "subscription_end_date",
    "days_remaining",
    "clinic_status",
    "admin_user",
    "tenant_storage",
    "tenant_last_login",
    "tenant_last_activity",
    "tenant_usage_status",
];

let tenant_usage_by_name = {};

const escape_tenant_html = (value) =>
    frappe.utils.escape_html(value == null ? "" : String(value));

/*
 * Native checkbox field for the Tenant Columns dialog.
 *
 * We intentionally do not use Frappe MultiCheck here.
 * The selected values are read directly from the native
 * checkbox inputs when Apply is pressed.
 */
const tenant_column_checkbox_field = (selected_columns) => ({
    fieldname: "tenant_columns",
    fieldtype: "HTML",
    options: `
        <div
            class="clinify-tenant-column-options"
            role="group"
            aria-label="${escape_tenant_html(__("Optional Columns"))}"
        >
            ${TENANT_COLUMN_OPTIONS.map((column) => {
                const checked = selected_columns.includes(column.fieldname)
                    ? " checked"
                    : "";

                return `
                    <label class="clinify-tenant-column-option">
                        <input
                            type="checkbox"
                            data-tenant-column="${escape_tenant_html(column.fieldname)}"
                            ${checked}
                        >
                        <span class="clinify-tenant-column-label">
                            ${escape_tenant_html(column.label)}
                        </span>
                    </label>
                `;
            }).join("")}
        </div>
    `,
});

const selected_tenant_columns_from_dialog = (dialog) =>
    dialog.$wrapper
        .find('input[type="checkbox"][data-tenant-column]:checked')
        .map(function () {
            return this.dataset.tenantColumn;
        })
        .get();

const format_tenant_storage = (bytes) => {
    if (bytes == null) return __("Unavailable");
    if (bytes < 1024) return `${bytes} B`;

    const units = ["KB", "MB", "GB", "TB"];
    let size = bytes / 1024;
    let unit = units[0];

    for (let index = 1; size >= 1024 && index < units.length; index += 1) {
        size /= 1024;
        unit = units[index];
    }

    return `${size.toFixed(size >= 10 ? 0 : 1)} ${unit}`;
};

const format_tenant_timestamp = (value) =>
    value ? frappe.datetime.str_to_user(value) : __("Never");

const format_tenant_age = (days) => {
    if (days == null) {
        return "";
    }

    return `${days} ${days === 1 ? __("day") : __("days")} ${__("ago")}`;
};

const tenant_days_remaining = (end_date) => {
    if (!end_date) {
        return null;
    }

    const today = frappe.datetime.str_to_obj(frappe.datetime.get_today());
    const expiry = frappe.datetime.str_to_obj(end_date);
    const milliseconds_per_day = 24 * 60 * 60 * 1000;

    return Math.ceil((expiry - today) / milliseconds_per_day);
};

frappe.listview_settings["Clinify Tenant"] = {
    hide_name_column: true,

    get_form_link(doc) {
        return `/app/clinify-tenant/${encodeURIComponent(cstr(doc.name))}`;
    },

    /*
     * The three identity columns are always visible. The remaining
     * visible columns follow the user's saved selection.
     * Usage columns are added only when selected in the Columns menu.
     */
    add_fields: [
        "tenant_id",
        "tenant_name",
        "site_name",
        "plan",
        "subscription_end_date",
        "days_remaining",
        "clinic_status",
        "administrator_name",
        "administrator_email",
    ],

    get_indicator(doc) {
        if (doc.clinic_status === "Active") {
            return [
                __("Active"),
                "green",
                "clinic_status,=,Active",
            ];
        }

        if (doc.clinic_status === "Suspended") {
            return [
                __("Suspended"),
                "orange",
                "clinic_status,=,Suspended",
            ];
        }

        if (doc.clinic_status === "Closed") {
            return [
                __("Closed"),
                "red",
                "clinic_status,=,Closed",
            ];
        }

        if (doc.clinic_status) {
            return [
                __(doc.clinic_status),
                "gray",
                `clinic_status,=,${doc.clinic_status}`,
            ];
        }

        return null;
    },

    onload(listview) {
        /*
         * Frappe's row checkbox/action controls remain outside
         * .level-left. Therefore this grid contains ONLY the actual
         * tenant data columns.
         */
        const original_setup_columns =
            listview.setup_columns.bind(listview);

        let selected_columns = DEFAULT_TENANT_COLUMNS.slice();
        try {
            const saved = window.localStorage.getItem(
                TENANT_COLUMNS_STORAGE_KEY
            );
            if (saved !== null) {
                const parsed = JSON.parse(saved);
                if (!Array.isArray(parsed)) {
                    throw new TypeError("Saved tenant columns are not an array.");
                }
                selected_columns = normalize_tenant_columns(parsed);
            }
        } catch (error) {
            console.error("Unable to load saved Tenant List columns.", error);
            frappe.msgprint({
                title: __("Unable to Load Columns"),
                message: __(
                    "Using the default tenant columns because the saved preference could not be read."
                ),
                indicator: "orange",
            });
        }
        let columns_ready = false;

        const usage_cache = new Map();

        const storage_widths = {
            tenant_id: "125px",
            tenant_name: "minmax(170px, 1.25fr)",
            site_name: "minmax(180px, 1.35fr)",
            plan: "125px",
            subscription_end_date: "120px",
            days_remaining: "90px",
            clinic_status: "105px",
            admin_user: "minmax(180px, 1.2fr)",
            tenant_storage: "115px",
            tenant_last_login: "135px",
            tenant_last_activity: "minmax(100px, 0.9fr)",
            tenant_usage_status: "155px",
        };

        const needs_usage = () =>
            selected_columns.some((fieldname) =>
                [
                    "tenant_storage",
                    "tenant_last_login",
                    "tenant_last_activity",
                    "tenant_usage_status",
                ].includes(fieldname)
            );

        const apply_grid_columns = () => {
            const template = listview.columns
                .map(
                    (column) =>
                        storage_widths[column.df.fieldname] ||
                        "minmax(110px, 1fr)"
                )
                .join(" ");

            listview.$result
                .find(
                    ".list-row-head .level-left, .list-row .level-left"
                )
                .each(function () {
                    this.style.setProperty(
                        "grid-template-columns",
                        template,
                        "important"
                    );
                });
        };

        const update_usage = () => {
            if (
                !columns_ready ||
                !needs_usage() ||
                !listview.data.length
            ) {
                return;
            }

            const tenant_names = listview.data.map((doc) => doc.name);
            const include_storage =
                selected_columns.includes("tenant_storage");

            const cache_key = JSON.stringify([
                tenant_names,
                include_storage,
            ]);

            if (usage_cache.has(cache_key)) {
                const cached = usage_cache.get(cache_key);

                if (cached) {
                    tenant_usage_by_name = cached;
                }

                return;
            }

            usage_cache.set(cache_key, null);

            frappe.call({
                method:
                    "clinify.clinify.doctype.clinify_tenant.clinify_tenant.get_tenant_usage",
                args: {
                    tenant_names: JSON.stringify(tenant_names),
                    include_storage,
                },
            })
                .then((response) => {
                    const results =
                        response.message &&
                        response.message.tenants;

                    if (!results) {
                        usage_cache.delete(cache_key);

                        frappe.msgprint({
                            title: __("Tenant Usage Unavailable"),
                            message: __(
                                "The tenant usage response was empty."
                            ),
                            indicator: "red",
                        });

                        return;
                    }

                    tenant_usage_by_name = {
                        ...tenant_usage_by_name,
                        ...results,
                    };

                    usage_cache.set(
                        cache_key,
                        tenant_usage_by_name
                    );

                    listview.render();
                })
                .catch(() => {
                    usage_cache.delete(cache_key);

                    frappe.msgprint({
                        title: __("Tenant Usage Unavailable"),
                        message: __(
                            "Unable to load tenant usage. Please refresh the list and try again."
                        ),
                        indicator: "red",
                    });
                });
        };

        listview.setup_columns = function () {
            original_setup_columns();

            const get_df = (fieldname) =>
                this.meta.fields.find(
                    (df) => df.fieldname === fieldname
                );

            const tenant_id = get_df("tenant_id");
            const tenant_name = get_df("tenant_name");
            const site_name = get_df("site_name");
            const plan = get_df("plan");

            const subscription_end_date =
                get_df("subscription_end_date");

            const days_remaining =
                get_df("days_remaining");

            const clinic_status_df =
                get_df("clinic_status");

            const clinic_status =
                selected_columns.includes("tenant_usage_status")
                    ? {
                          ...clinic_status_df,
                          label: __("Clinic Status"),
                      }
                    : clinic_status_df;

            const fields = {
                plan,
                subscription_end_date,
                days_remaining,
                clinic_status,

                admin_user: {
                    fieldname: "admin_user",
                    fieldtype: "Data",
                    label: __("Admin/User"),
                },

                tenant_storage: {
                    fieldname: "tenant_storage",
                    fieldtype: "Data",
                    label: __("Storage"),
                },

                tenant_last_login: {
                    fieldname: "tenant_last_login",
                    fieldtype: "Data",
                    label: __("Last Login"),
                },

                tenant_last_activity: {
                    fieldname: "tenant_last_activity",
                    fieldtype: "Data",
                    label: __("Last Activity"),
                },

                tenant_usage_status: {
                    fieldname: "tenant_usage_status",
                    fieldtype: "Data",
                    label: __("Status"),
                },
            };

            this.columns = [
                {
                    type: "Field",
                    df: tenant_id,
                },
                {
                    type: "Field",
                    df: tenant_name,
                },
                {
                    type: "Field",
                    df: site_name,
                },

                ...TENANT_COLUMN_ORDER.filter((fieldname) =>
                    selected_columns.includes(fieldname)
                ).map((fieldname) => ({
                    type: "Field",
                    df: fields[fieldname],
                })),
            ];
        };

        listview.setup_columns();
        listview.render_header(true);
        apply_grid_columns();

        const original_render =
            listview.render.bind(listview);

        listview.render = function () {
            const result = original_render();

            apply_grid_columns();
            update_usage();

            return result;
        };

        const original_get_header_html =
            listview.get_header_html.bind(listview);

        listview.get_header_html = function () {
            let html = original_get_header_html();

            TENANT_COLUMN_OPTIONS.forEach(({ fieldname }) => {
                if (
                    fieldname.startsWith("tenant_") ||
                    fieldname === "admin_user"
                ) {
                    html = html.replace(
                        `data-sort-by="${fieldname}"`,
                        ""
                    );
                }
            });

            return html;
        };

        const save_column_selection = (columns) => {
            const selected = normalize_tenant_columns(columns);
            try {
                window.localStorage.setItem(
                    TENANT_COLUMNS_STORAGE_KEY,
                    JSON.stringify(selected)
                );
            } catch (error) {
                console.error("Unable to save Tenant List columns.", error);
                frappe.msgprint({
                    title: __("Unable to Save Columns"),
                    message: __(
                        "Your column selection could not be saved in this browser."
                    ),
                    indicator: "red",
                });
                return false;
            }

            selected_columns = selected;
            columns_ready = true;
            listview.setup_columns();
            listview.render_header(true);
            listview.render();
            return true;
        };

        /*
         * ------------------------------------------------------------
         * TENANT COLUMNS DIALOG
         * ------------------------------------------------------------
         *
         * Use native HTML checkboxes instead of Frappe MultiCheck.
         *
         * This guarantees:
         *   1. Multiple selections remain checked.
         *   2. The checkmark is rendered by the browser.
         *   3. The dialog remains two-column.
         *   4. Apply reads every checked option directly.
         * ------------------------------------------------------------
         */
        listview.page.add_inner_button(
            __("Tenant Analytics"),
            () => {
                frappe.set_route("tenant-analytics");
            }
        );

        listview.page.add_inner_button(
            __("Columns"),
            () => {
                const dialog = new frappe.ui.Dialog({
                    title: __("Tenant Columns"),

                    fields: [
                        {
                            fieldname: "tenant_columns",
                            fieldtype: "HTML",
                            label: __("Optional Columns"),
                            options: `
                                <div class="clinify-tenant-columns-field">
                                    <div
                                        class="clinify-tenant-column-options"
                                        role="group"
                                        aria-label="${escape_tenant_html(
                                            __("Optional Columns")
                                        )}"
                                    >
                                        ${TENANT_COLUMN_OPTIONS.map(
                                            (column) => {
                                                const checked =
                                                    selected_columns.includes(
                                                        column.fieldname
                                                    )
                                                        ? " checked"
                                                        : "";

                                                return `
                                                    <label
                                                        class="clinify-tenant-column-option"
                                                    >
                                                        <input
                                                            type="checkbox"
                                                            data-tenant-column="${escape_tenant_html(
                                                                column.fieldname
                                                            )}"
                                                            ${checked}
                                                        >
                                                        <span class="clinify-tenant-column-label">
                                                            ${escape_tenant_html(
                                                                column.label
                                                            )}
                                                        </span>
                                                    </label>
                                                `;
                                            }
                                        ).join("")}
                                    </div>
                                </div>
                            `,
                        },
                    ],
                });

                dialog.set_primary_action(
                    __("Apply"),
                    () => {
                        const selected =
                            selected_tenant_columns_from_dialog(
                                dialog
                            );

                        if (save_column_selection(selected)) {
                            dialog.hide();
                        }
                    }
                );

                dialog.set_secondary_action_label(
                    __("Reset to Default")
                );
                dialog.set_secondary_action(() => {
                    if (
                        save_column_selection(
                            DEFAULT_TENANT_COLUMNS.slice()
                        )
                    ) {
                        dialog.hide();
                    }
                });

                dialog.show();

                /*
                 * Native checkbox styling.
                 *
                 * Explicitly restore the browser checkbox appearance
                 * so the checked state is visually obvious.
                 */
                const dialog_style_id =
                    "clinify-tenant-columns-dialog-style";

                const existing_style =
                    document.getElementById(dialog_style_id);

                if (existing_style) {
                    existing_style.remove();
                }

                const dialog_style =
                    document.createElement("style");

                dialog_style.id = dialog_style_id;

                dialog_style.textContent = `
                    .modal-dialog:has(
                        .clinify-tenant-column-options
                    ) {
                        max-width: 620px !important;
                    }

                    .clinify-tenant-columns-field {
                        width: 100%;
                        padding: 4px 0 8px;
                    }

                    .clinify-tenant-column-options {
                        display: grid;
                        grid-template-columns: 1fr 1fr;
                        column-gap: 42px;
                        row-gap: 14px;
                        width: 100%;
                    }

                    .clinify-tenant-column-option {
                        display: flex !important;
                        align-items: center !important;
                        gap: 10px !important;
                        min-width: 0 !important;
                        margin: 0 !important;
                        padding: 2px 0 !important;
                        cursor: pointer !important;
                        user-select: none !important;
                    }

                    .clinify-tenant-column-option
                        input[type="checkbox"] {
                        appearance: auto !important;
                        -webkit-appearance: checkbox !important;
                        display: inline-block !important;
                        position: static !important;
                        width: 16px !important;
                        height: 16px !important;
                        min-width: 16px !important;
                        min-height: 16px !important;
                        margin: 0 !important;
                        padding: 0 !important;
                        opacity: 1 !important;
                        visibility: visible !important;
                        pointer-events: auto !important;
                    }

                    .clinify-tenant-column-label {
                        display: inline-block !important;
                        min-width: 0 !important;
                        line-height: 1.35 !important;
                        cursor: pointer !important;
                    }

                    @media (max-width: 600px) {
                        .clinify-tenant-column-options {
                            grid-template-columns: 1fr;
                            column-gap: 0;
                        }
                    }
                `;

                document.head.appendChild(dialog_style);
            }
        );

        columns_ready = true;
        listview.setup_columns();
        listview.render_header(true);
        listview.render();

        /*
         * ------------------------------------------------------------
         * FINAL VISUAL LAYOUT
         * ------------------------------------------------------------
         */
        const style_id =
            "clinify-tenant-final-registry-layout";

        const old_style =
            document.getElementById(style_id);

        if (old_style) {
            old_style.remove();
        }

        const style =
            document.createElement("style");

        style.id = style_id;

        style.textContent = `
            /*
             * ========================================================
             * TENANT REGISTRY — MAIN GRID
             * ========================================================
             *
             * The default is exactly seven tenant data columns:
             *
             * Tenant ID
             * Clinic Name
             * Tenant Site
             * Plan
             * Admin/User
             * Storage
             * Last Activity
             *
             * Optional columns follow the user's saved selection.
             * Frappe checkbox and row actions are outside .level-left.
             */

            .list-row-head .level-left,
            .list-row .level-left {
                display: grid !important;

                grid-template-columns:
                    125px
                    minmax(170px, 1.25fr)
                    minmax(180px, 1.35fr)
                    125px
                    minmax(180px, 1.2fr)
                    115px
                    minmax(100px, 0.9fr) !important;

                align-items: center !important;

                width: 100% !important;
                min-width: 0 !important;

                flex: 1 1 auto !important;

                column-gap: 0 !important;
                row-gap: 0 !important;

                overflow: visible !important;
            }

            /*
             * Every tenant cell is one grid item.
             */

            .list-row .level-left {
                width: calc(100% - 44px) !important;
                min-width: 0 !important;
            }

            .list-row .level-right {
                flex: 0 0 auto !important;
                width: 44px !important;
                min-width: 44px !important;
            }

            .list-row-head .level-left {
                width: 100% !important;
                min-width: 0 !important;
            }

            .list-row-head .list-row-col,
            .list-row .level-left > .list-row-col {
                display: flex !important;

                box-sizing: border-box !important;

                flex: none !important;

                width: auto !important;
                min-width: 0 !important;
                max-width: none !important;

                margin: 0 !important;

                padding-left: 0 !important;
                padding-right: 14px !important;

                align-items: center !important;

                overflow: hidden !important;

                text-overflow: clip !important;
            }

            /*
             * ========================================================
             * HEADER
             * ========================================================
             */

            .list-row-head {
                min-height: 54px !important;
                height: auto !important;

                box-sizing: border-box !important;
            }

            .list-row-head .list-row-col {
                min-height: 44px !important;
                height: auto !important;

                font-weight: 600 !important;

                color: var(--text-color) !important;

                line-height: 1.25 !important;

                white-space: normal !important;

                word-break: normal !important;
                overflow-wrap: normal !important;

                overflow: visible !important;
                text-overflow: clip !important;
            }

            /*
             * ========================================================
             * DATA ROWS
             * ========================================================
             */

            .list-row-container {
                min-height: 62px !important;
                height: auto !important;
            }

            .list-row-container .list-row {
                min-height: 62px !important;
                height: auto !important;

                align-items: center !important;

                box-sizing: border-box !important;
            }

            .list-row .list-row-col {
                min-height: 50px !important;
                height: auto !important;

                line-height: 1.35 !important;

                white-space: normal !important;
                overflow-wrap: anywhere !important;
                word-break: break-word !important;
                overflow: visible !important;
                text-overflow: clip !important;
            }

            /*
             * ========================================================
             * FORCE WRAP INSIDE FRAPPE INTERNAL CONTENT
             * ========================================================
             */

            .clinify-tenant-admin-name,
            .clinify-tenant-admin-email {
                display: block !important;
                width: 100% !important;
                max-width: 100% !important;
                white-space: normal !important;
                overflow-wrap: anywhere !important;
                word-break: normal !important;
            }

            .clinify-tenant-admin-name {
                font-weight: 500 !important;
            }

            .clinify-tenant-admin-email {
                margin-left: 0 !important;
            }

            .list-row .list-row-col .ellipsis,
            .list-row .list-row-col a.ellipsis,
            .list-row .list-row-col span.ellipsis {
                display: block !important;

                box-sizing: border-box !important;

                width: 100% !important;
                max-width: 100% !important;

                margin: 0 !important;

                white-space: normal !important;

                overflow: visible !important;

                text-overflow: clip !important;

                word-break: normal !important;

                overflow-wrap: anywhere !important;

                line-height: 1.35 !important;
            }

            /*
             * ========================================================
             * TENANT ID
             * ========================================================
             */

            .list-row .level-left
                > .list-row-col:nth-child(1) {
                justify-content: flex-start !important;
                align-items: center !important;

                white-space: normal !important;

                overflow: hidden !important;

                word-break: normal !important;
                overflow-wrap: anywhere !important;
            }

            .list-row .level-left
                > .list-row-col:nth-child(1) > *,
            .list-row .level-left
                > .list-row-col:nth-child(1) a {
                display: block !important;

                width: 100% !important;
                max-width: 100% !important;

                margin: 0 !important;

                white-space: normal !important;

                overflow: visible !important;

                text-overflow: clip !important;

                word-break: normal !important;

                overflow-wrap: anywhere !important;

                line-height: 1.35 !important;

                font-weight: 600 !important;
            }

            /*
             * ========================================================
             * CLINIC NAME
             * ========================================================
             */

            .list-row .level-left
                > .list-row-col:nth-child(2) {
                justify-content: flex-start !important;
                align-items: center !important;

                white-space: normal !important;

                overflow: hidden !important;

                word-break: normal !important;
                overflow-wrap: anywhere !important;
            }

            .list-row .level-left
                > .list-row-col:nth-child(2) > *,
            .list-row .level-left
                > .list-row-col:nth-child(2) a,
            .list-row .level-left
                > .list-row-col:nth-child(2) span {
                display: block !important;

                width: 100% !important;
                max-width: 100% !important;

                margin: 0 !important;

                white-space: normal !important;

                overflow: visible !important;

                text-overflow: clip !important;

                word-break: normal !important;

                overflow-wrap: anywhere !important;

                line-height: 1.35 !important;

                font-weight: 600 !important;
            }

            /*
             * ========================================================
             * SITE / PLAN / VALID UNTIL
             * ========================================================
             */

            .list-row .level-left
                > .list-row-col:nth-child(3),
            .list-row .level-left
                > .list-row-col:nth-child(4),
            .list-row .level-left
                > .list-row-col:nth-child(5) {
                justify-content: flex-start !important;
                align-items: center !important;

                white-space: normal !important;

                overflow: hidden !important;

                text-overflow: clip !important;

                word-break: normal !important;
                overflow-wrap: anywhere !important;
            }

            /*
             * ========================================================
             * DAYS LEFT
             * ========================================================
             */

            .list-row-head .list-row-col[data-fieldname="days_remaining"],
            .list-row .level-left
                > .list-row-col[data-fieldname="days_remaining"] {
                justify-content: center !important;

                text-align: center !important;

                white-space: nowrap !important;

                word-break: normal !important;
                overflow-wrap: normal !important;

                overflow: visible !important;
            }

            /*
             * ========================================================
             * STATUS
             * ========================================================
             */

            .list-row-head .list-row-col[data-fieldname="clinic_status"],
            .list-row .level-left
                > .list-row-col[data-fieldname="clinic_status"] {
                justify-content: center !important;

                text-align: center !important;

                white-space: nowrap !important;

                word-break: normal !important;
                overflow-wrap: normal !important;

                overflow: visible !important;
            }

            .list-row .level-left
                > .list-row-col[data-fieldname="clinic_status"]
                .indicator-pill {
                display: inline-flex !important;

                align-items: center !important;
                justify-content: center !important;

                flex: 0 0 auto !important;

                white-space: nowrap !important;

                max-width: 100% !important;
            }

            /*
             * ========================================================
             * LAST ACTIVITY
             * ========================================================
             */

            .list-row-head
                .list-row-col[data-fieldname="tenant_last_activity"],
            .list-row .level-left
                > .list-row-col[data-fieldname="tenant_last_activity"] {
                justify-content: flex-start !important;
                text-align: left !important;
                min-width: 0 !important;
                white-space: normal !important;
                overflow-wrap: anywhere !important;
                word-break: normal !important;
                overflow: hidden !important;
                text-overflow: clip !important;
            }

            .list-row .level-left
                > .list-row-col[data-fieldname="tenant_last_activity"] > * {
                display: block !important;
                min-width: 0 !important;
                max-width: 100% !important;
                white-space: normal !important;
                overflow-wrap: anywhere !important;
                word-break: normal !important;
            }

            /*
             * ========================================================
             * LEFT FILTER SIDEBAR
             * ========================================================
             */

            .list-sidebar {
                box-sizing: border-box !important;

                width: 250px !important;
                min-width: 250px !important;
                max-width: 250px !important;

                padding: 0 14px 18px 14px !important;

                overflow: visible !important;
            }

            .list-sidebar .list-sidebar-section {
                box-sizing: border-box !important;

                width: 100% !important;

                margin: 0 0 22px 0 !important;

                padding: 0 !important;
            }

            .list-sidebar .section-head,
            .list-sidebar .section-title,
            .list-sidebar
                .list-sidebar-section > label {
                display: block !important;

                box-sizing: border-box !important;

                width: 100% !important;

                margin: 0 0 10px 0 !important;

                padding: 0 4px !important;

                text-align: left !important;

                line-height: 1.25 !important;
            }

            .list-sidebar .form-group,
            .list-sidebar .frappe-control,
            .list-sidebar .input-group,
            .list-sidebar .control-input,
            .list-sidebar .control-value,
            .list-sidebar .awesomplete,
            .list-sidebar .input-with-feedback {
                box-sizing: border-box !important;

                width: 100% !important;
                max-width: 100% !important;

                margin-left: 0 !important;
                margin-right: 0 !important;
            }

            .list-sidebar .form-control {
                box-sizing: border-box !important;

                width: 100% !important;

                min-width: 0 !important;

                height: 46px !important;
                min-height: 46px !important;

                margin: 0 !important;

                padding: 0 12px !important;

                border-radius: 10px !important;
            }

            .list-sidebar .form-group
                + .form-group,
            .list-sidebar .frappe-control
                + .frappe-control {
                margin-top: 12px !important;
            }

            .list-sidebar a,
            .list-sidebar .btn-link {
                display: block !important;

                box-sizing: border-box !important;

                width: 100% !important;

                margin: 0 !important;

                padding: 7px 4px !important;

                text-align: left !important;

                line-height: 1.35 !important;
            }

            .list-sidebar input[type="text"],
            .list-sidebar input.form-control {
                box-sizing: border-box !important;

                width: 100% !important;

                max-width: 100% !important;

                height: 46px !important;

                border-radius: 10px !important;
            }

            /*
             * ========================================================
             * INTERNAL NAME FIELD
             * ========================================================
             */

            .list-row-col[data-fieldname="name"] {
                display: none !important;
            }

            /*
             * ========================================================
             * RESPONSIVE
             * ========================================================
             */

            @media (max-width: 1250px) {
                .list-sidebar {
                    width: 225px !important;
                    min-width: 225px !important;
                    max-width: 225px !important;
                }

                .list-row-head .level-left {
                    width: 100% !important;
                }

                .list-row .level-left {
                    width: calc(100% - 44px) !important;
                }
            }
        `;

        document.head.appendChild(style);

        /*
         * Keep Tenant Registry layout CSS scoped to the Tenant List route.
         * Frappe is an SPA, so this style element can survive navigation
         * to other List pages. Disable it whenever the active route is not
         * the Clinify Tenant list.
         */
        const sync_tenant_registry_style = () => {
            const route = document.body?.getAttribute("data-route") || "";
            style.media = route.startsWith("List/Clinify Tenant")
                ? ""
                : "not all";
        };

        sync_tenant_registry_style();

        const tenant_registry_route_observer =
            new MutationObserver(sync_tenant_registry_style);

        tenant_registry_route_observer.observe(document.body, {
            attributes: true,
            attributeFilter: ["data-route"],
        });
    },

    formatters: {
        subscription_end_date(value, df, doc) {
            const formatted = frappe.format(value, df, null, doc);
            const daysRemaining = tenant_days_remaining(value);

            return daysRemaining !== null && daysRemaining <= 30
                ? `<span class="text-danger">${escape_tenant_html(formatted)}</span>`
                : escape_tenant_html(formatted);
        },

        tenant_id(value, df, doc) {
            return `<a href="/app/clinify-tenant/${encodeURIComponent(
                cstr(doc.name)
            )}">${escape_tenant_html(value)}</a>`;
        },

        tenant_name(value, df, doc) {
            return `<a href="/app/clinify-tenant/${encodeURIComponent(
                cstr(doc.name)
            )}">${escape_tenant_html(value)}</a>`;
        },

        admin_user(value, df, doc) {
            const name =
                doc.administrator_name ||
                doc.administrator_email ||
                "";

            const email = doc.administrator_name
                ? doc.administrator_email
                : "";

            return `
                <span class="clinify-tenant-admin-name">
                    ${escape_tenant_html(name)}
                </span>${
                    email
                        ? `<span class="clinify-tenant-admin-email"> ${escape_tenant_html(
                              email
                          )}</span>`
                        : ""
                }
            `;
        },

        tenant_storage(value, df, doc) {
            const usage =
                tenant_usage_by_name[doc.name];

            return usage
                ? escape_tenant_html(
                      format_tenant_storage(
                          usage.storage_bytes
                      )
                  )
                : __("Loading");
        },

        tenant_last_login(value, df, doc) {
            const usage =
                tenant_usage_by_name[doc.name];

            return usage
                ? escape_tenant_html(
                      format_tenant_timestamp(
                          usage.last_login
                      )
                  )
                : __("Loading");
        },

        tenant_last_activity(value, df, doc) {
            const usage =
                tenant_usage_by_name[doc.name];

            if (!usage) {
                return __("Loading");
            }

            if (!usage.last_activity) {
                return __("Never");
            }

            return escape_tenant_html(
                format_tenant_age(
                    usage.activity_age_days
                )
            );
        },

        tenant_usage_status(value, df, doc) {
            const usage =
                tenant_usage_by_name[doc.name];

            if (!usage) {
                return __("Loading");
            }

            const status =
                usage.status || __("Never Used");

            const status_style = {
                Active: {
                    color: "green",
                    icon: "🟢",
                },

                "At Risk": {
                    color: "orange",
                    icon: "🟠",
                },

                Dormant: {
                    color: "red",
                    icon: "🔴",
                },

                "Never Used": {
                    color: "gray",
                    icon: "⚪",
                },
            }[status] || {
                color: "gray",
                icon: "⚪",
            };

            return `
                <span class="indicator-pill ${status_style.color}">
                    ${status_style.icon}
                    ${escape_tenant_html(status)}
                </span>
            `;
        },

        days_remaining(value, df, doc) {
            return tenant_days_remaining(doc.subscription_end_date) ?? "";
        },
    },
};
