frappe.pages["tenant-analytics"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper,
        title: __("Tenant Analytics"),
        single_column: true,
    });

    page.main.html(`
        <style>
            .tenant-analytics {
                padding: 8px 4px 32px;
            }

            .tenant-analytics-selector {
                margin-bottom: 18px;
                padding: 14px 16px;
                background: var(--blue-50, #eff6ff);
                border: 1px solid var(--blue-100, #dbeafe);
                border-radius: 10px;
            }

            .tenant-analytics-selector-row {
                display: flex;
                align-items: center;
                justify-content: space-between;
                gap: 16px;
            }

            .tenant-analytics-selector-content {
                flex: 1;
                min-width: 0;
            }

            .tenant-analytics-selector-label {
                margin-bottom: 6px;
                font-size: 13px;
                font-weight: 600;
                color: var(--text-muted);
            }

            .tenant-analytics-selector-control {
                max-width: 520px;
            }

            .tenant-analytics-selector-help {
                margin-top: 6px;
                color: var(--text-muted);
                font-size: 12px;
            }

            .tenant-analytics-heading {
                display: flex;
                align-items: center;
                gap: 14px;
                margin-bottom: 18px;
            }

            .tenant-analytics-logo {
                width: 64px;
                height: 64px;
                flex: 0 0 64px;
                object-fit: contain;
            }

            .tenant-analytics-name {
                margin: 0;
                font-size: 22px;
                font-weight: 600;
            }

            .tenant-analytics-cards,
            .tenant-analytics-details {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 14px;
                margin-bottom: 20px;
            }

            .tenant-analytics-card,
            .tenant-analytics-section {
                padding: 16px;
                background: var(--card-bg);
                border: 1px solid var(--border-color);
                border-radius: 10px;
            }

            .tenant-analytics-card {
                border-top-width: 3px;
            }

            .tenant-analytics-card:nth-child(1) {
                border-top-color: var(--green-500, #22a06b);
                background: var(--green-50, #f0fdf4);
            }

            .tenant-analytics-card:nth-child(2) {
                border-top-color: var(--blue-500, #3b82f6);
                background: var(--blue-50, #eff6ff);
            }

            .tenant-analytics-card:nth-child(3) {
                border-top-color: var(--orange-500, #f59e0b);
                background: var(--orange-50, #fff7ed);
            }

            .tenant-analytics-card:nth-child(4) {
                border-top-color: var(--purple-500, #8b5cf6);
                background: var(--purple-50, #faf5ff);
            }

            .tenant-analytics-label {
                margin-bottom: 7px;
                color: var(--text-muted);
                font-size: 13px;
            }

            .tenant-analytics-value {
                overflow-wrap: anywhere;
                font-weight: 600;
            }

            .tenant-analytics-value.status-active {
                color: var(--green-600, #16a34a);
            }

            .tenant-analytics-value.status-suspended {
                color: var(--orange-600, #ea580c);
            }

            .tenant-analytics-value.status-closed {
                color: var(--red-600, #dc2626);
            }

            .tenant-analytics-value.remaining-normal {
                color: var(--text-color);
            }

            .tenant-analytics-value.remaining-attention {
                color: var(--orange-700, #c2410c);
            }

            .tenant-analytics-value.remaining-alert,
            .tenant-analytics-value.remaining-expired {
                color: var(--red-700, #b91c1c);
            }

            .tenant-analytics-plan {
                display: inline-block;
                padding: 2px 8px;
                border-radius: 999px;
            }

            .tenant-analytics-plan.plan-trial,
            .tenant-analytics-subscription.subscription-trial {
                color: var(--yellow-700, #b45309);
                background: var(--yellow-50, #fffbeb);
            }

            .tenant-analytics-plan.plan-monthly {
                color: var(--blue-700, #1d4ed8);
                background: var(--blue-50, #eff6ff);
            }

            .tenant-analytics-plan.plan-yearly,
            .tenant-analytics-subscription.subscription-active {
                color: var(--green-700, #15803d);
                background: var(--green-50, #f0fdf4);
            }

            .tenant-analytics-subscription.subscription-expired,
            .tenant-analytics-subscription.subscription-cancelled,
            .tenant-analytics-subscription.subscription-inactive {
                color: var(--red-700, #b91c1c);
                background: var(--red-50, #fef2f2);
            }

            .tenant-analytics-subscription.subscription-suspended,
            .tenant-analytics-subscription.subscription-pending {
                color: var(--orange-700, #c2410c);
                background: var(--orange-50, #fff7ed);
            }

            .tenant-analytics-section {
                margin-bottom: 18px;
            }

            .tenant-analytics-section h3 {
                margin: 0 0 16px;
                font-size: 17px;
            }

            .tenant-analytics-storage-card {
                display: inline-block;
                min-width: 220px;
                max-width: 100%;
                margin-bottom: 18px;
                padding: 14px 16px;
                background: var(--card-bg);
                border: 1px solid var(--border-color);
                border-radius: 10px;
            }

            .tenant-analytics-storage-value {
                font-weight: 600;
            }

            .tenant-analytics-graph {
                display: grid;
                grid-template-columns: repeat(30, minmax(0, 1fr));
                align-items: end;
                gap: 4px;
                height: 54px;
            }

            .tenant-analytics-bar {
                height: 10px;
                background: var(--gray-300, #d1d5db);
                border-radius: 3px 3px 0 0;
                transition: height 120ms ease;
            }

            .tenant-analytics-bar.active {
                height: 48px;
                background: var(--blue-500, #3b82f6);
            }

            .tenant-analytics-unavailable {
                color: var(--text-muted);
            }

            @media (max-width: 800px) {
                .tenant-analytics-cards,
                .tenant-analytics-details {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }
            }

            @media (max-width: 500px) {
                .tenant-analytics-cards,
                .tenant-analytics-details {
                    grid-template-columns: 1fr;
                }

                .tenant-analytics-selector-control {
                    max-width: none;
                }
            }
        </style>

        <div class="tenant-analytics">
            <div class="tenant-analytics-selector">
                <div class="tenant-analytics-selector-label">
                    ${__("Clinic / Tenant")}
                </div>
                <div class="tenant-analytics-selector-row">
                    <div class="tenant-analytics-selector-content">
                        <div
                            class="tenant-analytics-selector-control"
                            data-tenant-selector
                        ></div>
                        <div class="tenant-analytics-selector-help">
                            ${__("Select a clinic to view its operational analytics.")}
                        </div>
                    </div>
                    <img
                        class="tenant-analytics-logo"
                        data-clinic-logo
                        alt=""
                        hidden
                    >
                </div>
            </div>

            <div class="tenant-analytics-heading">
                <h2 class="tenant-analytics-name" data-tenant-name>
                    ${__("Select a tenant")}
                </h2>
            </div>

            <div class="tenant-analytics-cards">
                <div class="tenant-analytics-card">
                    <div class="tenant-analytics-label">
                        ${__("Tenant Status")}
                    </div>
                    <div class="tenant-analytics-value" data-status>—</div>
                </div>

                <div class="tenant-analytics-card">
                    <div class="tenant-analytics-label">
                        ${__("Last Login")}
                    </div>
                    <div class="tenant-analytics-value" data-last-login>—</div>
                </div>

                <div class="tenant-analytics-card">
                    <div class="tenant-analytics-label">
                        ${__("Last Activity")}
                    </div>
                    <div class="tenant-analytics-value" data-last-activity>—</div>
                </div>

                <div class="tenant-analytics-card">
                    <div class="tenant-analytics-label">
                        ${__("Active Days — Last 30 Days")}
                    </div>
                    <div class="tenant-analytics-value" data-active-days>—</div>
                </div>
            </div>

            <section class="tenant-analytics-section">
                <h3>${__("30-Day Login Activity")}</h3>
                <div data-activity></div>
            </section>

            <section class="tenant-analytics-section">
                <h3>${__("Tenant Information")}</h3>
                <div class="tenant-analytics-details" data-details></div>
            </section>

            <div class="tenant-analytics-storage-card">
                <div class="tenant-analytics-label">
                    ${__("Storage Used")}
                </div>
                <div
                    class="tenant-analytics-storage-value"
                    data-storage-used
                >—</div>
            </div>
        </div>
    `);

    const root = $(page.main);

    const escape = (value) =>
        frappe.utils.escape_html(
            value == null || value === "" ? "—" : String(value)
        );

    const displayDate = (value) =>
        value ? frappe.datetime.str_to_user(value) : __("Never");

    const formatStorage = (bytes) => {
        if (
            bytes == null ||
            !Number.isFinite(Number(bytes)) ||
            Number(bytes) < 0
        ) {
            return __("Unavailable");
        }
        if (bytes < 1024) {
            return `${bytes} B`;
        }

        const units = ["KB", "MB", "GB", "TB"];
        let size = Number(bytes) / 1024;
        let unit = units[0];
        for (let index = 1; size >= 1024 && index < units.length; index += 1) {
            size /= 1024;
            unit = units[index];
        }

        return `${size.toFixed(size >= 10 ? 0 : 1)} ${unit}`;
    };

    const parseDate = (value) => {
        const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || "");
        if (!match) {
            return null;
        }

        const year = Number(match[1]);
        const month = Number(match[2]) - 1;
        const day = Number(match[3]);
        const timestamp = Date.UTC(year, month, day);
        const date = new Date(timestamp);

        if (
            date.getUTCFullYear() !== year ||
            date.getUTCMonth() !== month ||
            date.getUTCDate() !== day
        ) {
            return null;
        }

        return { year, month, day, timestamp };
    };

    const formatSubscriptionDate = (value) => {
        const date = parseDate(value);
        if (!date) {
            return "—";
        }

        return `${String(date.day).padStart(2, "0")}-${String(
            date.month + 1
        ).padStart(2, "0")}-${date.year}`;
    };

    const remainingSubscription = (endDate, subscriptionStatus) => {
        const today = parseDate(frappe.datetime.get_today());
        const end = parseDate(endDate);
        if (!today || !end) {
            return { value: "—", valueClass: "" };
        }
        if (end.timestamp < today.timestamp) {
            return {
                value: __("Expired"),
                valueClass: "remaining-expired",
            };
        }

        const daysRemaining = Math.round(
            (end.timestamp - today.timestamp) / 86400000
        );
        let months = (end.year - today.year) * 12 + end.month - today.month;
        const monthAnchor = (offset) => {
            const monthIndex = today.year * 12 + today.month + offset;
            const year = Math.floor(monthIndex / 12);
            const month = monthIndex % 12;
            const lastDay = new Date(
                Date.UTC(year, month + 1, 0)
            ).getUTCDate();
            return Date.UTC(year, month, Math.min(today.day, lastDay));
        };

        if (monthAnchor(months) > end.timestamp) {
            months -= 1;
        }
        const days = Math.round(
            (end.timestamp - monthAnchor(months)) / 86400000
        );

        const remainingParts = [];
        if (months > 0) {
            remainingParts.push(
                `${months} ${months === 1 ? __("Month") : __("Months")}`
            );
        }
        if (days > 0 || remainingParts.length === 0) {
            remainingParts.push(
                `${days} ${days === 1 ? __("Day") : __("Days")}`
            );
        }

        return {
            value: remainingParts.join(" "),
            valueClass:
                daysRemaining <= 30
                    ? "remaining-alert"
                    : subscriptionStatus === "Active"
                      ? "remaining-attention"
                      : "remaining-normal",
        };
    };

    const setValue = (selector, value) => {
        root.find(selector).text(
            value == null || value === "" ? "—" : value
        );
    };

    const renderTenant = (data) => {
        const tenant = data.tenant || {};
        const usageAvailable = data.usage_available !== false;
        const activity = data.activity || [];

        const clinicLogo = root.find("[data-clinic-logo]");
        if (tenant.clinic_logo) {
            clinicLogo
                .attr("src", tenant.clinic_logo)
                .attr(
                    "alt",
                    `${tenant.tenant_name || __("Clinic")} ${__("logo")}`
                )
                .prop("hidden", false);
        } else {
            clinicLogo.removeAttr("src").attr("alt", "").prop("hidden", true);
        }

        setValue(
            "[data-tenant-name]",
            tenant.tenant_name || __("Tenant")
        );

        const statusValue = root.find("[data-status]");
        statusValue
            .removeClass(
                "status-active status-suspended status-closed"
            )
            .text(
                tenant.status == null || tenant.status === ""
                    ? "—"
                    : tenant.status
            );

        if (tenant.status === "Active") {
            statusValue.addClass("status-active");
        } else if (tenant.status === "Suspended") {
            statusValue.addClass("status-suspended");
        } else if (tenant.status === "Closed") {
            statusValue.addClass("status-closed");
        }

        setValue(
            "[data-last-login]",
            usageAvailable
                ? displayDate(tenant.last_login)
                : __("Usage unavailable")
        );

        setValue(
            "[data-last-activity]",
            usageAvailable
                ? displayDate(tenant.last_activity)
                : __("Usage unavailable")
        );

        setValue(
            "[data-active-days]",
            usageAvailable
                ? tenant.active_days_30 ?? 0
                : __("Usage unavailable")
        );
        setValue(
            "[data-storage-used]",
            formatStorage(tenant.storage_bytes)
        );

        const graph = root.find("[data-activity]");

        if (!usageAvailable) {
            graph.html(
                `<p class="tenant-analytics-unavailable">${escape(
                    __("Usage unavailable")
                )}</p>`
            );
        } else {
            const bars = activity
                .map((day) => {
                    const loginCount =
                        Number(day.successful_login_count) || 0;
                    const tooltip = `${day.date}: ${loginCount} ${
                        loginCount === 1
                            ? __("successful login")
                            : __("successful logins")
                    }`;

                    return `
                        <span
                            class="tenant-analytics-bar${
                                day.active ? " active" : ""
                            }"
                            title="${escape(tooltip)}"
                            aria-label="${escape(tooltip)}"
                        ></span>
                    `;
                })
                .join("");

            graph.html(`
                <div
                    class="tenant-analytics-graph"
                    aria-label="${escape(
                        __(
                            "Daily login activity over the last 30 days"
                        )
                    )}"
                >
                    ${bars}
                </div>
            `);
        }

        const planName = String(tenant.plan || "").toUpperCase();
        const billingCycle = String(tenant.billing_cycle || "").toLowerCase();
        const planClass =
            tenant.plan_type === "Trial" || planName.includes("TRIAL")
                ? "plan-trial"
                : billingCycle === "monthly" || planName.includes("MONTHLY")
                  ? "plan-monthly"
                  : billingCycle === "yearly" || planName.includes("YEARLY")
                    ? "plan-yearly"
                    : "";
        const subscriptionClass = {
            Active: "subscription-active",
            Trial: "subscription-trial",
            Expired: "subscription-expired",
            Suspended: "subscription-suspended",
            Cancelled: "subscription-cancelled",
            Inactive: "subscription-inactive",
            Pending: "subscription-pending",
        }[tenant.subscription_status] || "";
        const remaining = remainingSubscription(
            tenant.subscription_end_date,
            tenant.subscription_status
        );

        const details = [
            { label: __("Admin"), value: tenant.tenant_name },
            {
                label: __("Remaining"),
                value: remaining.value,
                valueClass: `tenant-analytics-remaining ${remaining.valueClass}`,
            },
            {
                label: __("Administrator Email"),
                value: tenant.administrator_email,
            },
            {
                label: __("Plan"),
                value: tenant.plan,
                valueClass: `tenant-analytics-plan ${planClass}`,
            },
            {
                label: __("Admin Name"),
                value: tenant.administrator_name,
            },
            {
                label: __("Admin Phone"),
                value: tenant.registered_phone || __("Not available"),
            },
            {
                label: __("Subscription Status"),
                value: tenant.subscription_status,
                valueClass: `tenant-analytics-subscription ${subscriptionClass}`,
            },
            {
                label: __("Valid Until"),
                value: formatSubscriptionDate(
                    tenant.subscription_end_date
                ),
                valueClass: `tenant-analytics-remaining ${remaining.valueClass}`,
            },
        ];

        root.find("[data-details]").html(
            details
                .map(({ label, value, valueClass = "" }) => `
                        <div>
                            <div class="tenant-analytics-label">
                                ${escape(label)}
                            </div>
                            <div class="tenant-analytics-value ${valueClass}">
                                ${escape(value)}
                            </div>
                        </div>
                    `)
                .join("")
        );
    };

    const loadTenant = (tenantName) => {
        root.find("[data-clinic-logo]")
            .removeAttr("src")
            .attr("alt", "")
            .prop("hidden", true);

        if (!tenantName) {
            setValue("[data-tenant-name]", __("Select a tenant"));
            root.find("[data-details]").empty();
            root.find("[data-activity]").empty();
            setValue("[data-storage-used]", "—");

            root.find(
                "[data-status], [data-last-login], [data-last-activity], [data-active-days]"
            )
                .removeClass(
                    "status-active status-suspended status-closed"
                )
                .text("—");

            return;
        }

        setValue(
            "[data-tenant-name]",
            __("Loading tenant analytics...")
        );

        root.find(
            "[data-status], [data-last-login], [data-last-activity], [data-active-days]"
        )
            .removeClass(
                "status-active status-suspended status-closed"
            )
            .text("—");

        root.find("[data-details], [data-activity]").empty();
        setValue("[data-storage-used]", "—");

        frappe.call({
            method: "clinify.api.tenant_analytics.get_tenant_analytics",
            args: {
                tenant_name: tenantName,
            },
        })
            .then((response) => {
                renderTenant(response.message || {});
            })
            .catch(() => {
                setValue(
                    "[data-tenant-name]",
                    __("Tenant analytics could not be loaded.")
                );

                root.find("[data-activity]").html(
                    `<p class="tenant-analytics-unavailable">${escape(
                        __("Usage unavailable")
                    )}</p>`
                );
                setValue("[data-storage-used]", __("Usage unavailable"));
            });
    };

    const tenantSelector = $("<select>", {
        class: "form-control",
        "aria-label": __("Clinic / Tenant"),
    })
        .appendTo(root.find("[data-tenant-selector]"))
        .append(
            $("<option>")
                .val("")
                .text(__("Loading clinics..."))
        )
        .prop("disabled", true);

    tenantSelector.on("change", function () {
        loadTenant(this.value);
    });

    frappe.db
        .get_list("Clinify Tenant", {
            fields: ["name", "tenant_name", "site_name"],
            order_by: "modified desc",
            limit_page_length: 500,
        })
        .then((tenants) => {
            tenantSelector
                .empty()
                .append(
                    $("<option>")
                        .val("")
                        .text(__("Select a clinic..."))
                );

            if (!tenants || !tenants.length) {
                tenantSelector
                    .find("option")
                    .first()
                    .text(__("No clinics found"));
                return;
            }

            tenants.forEach((tenant) => {
                const label =
                    [tenant.tenant_name || __("Unnamed clinic"), tenant.site_name]
                        .filter(Boolean)
                        .join(" — ");

                tenantSelector.append(
                    $("<option>").val(tenant.name).text(label)
                );
            });

            tenantSelector.prop("disabled", false);
            tenantSelector.val(tenants[0].name).trigger("change");
        })
        .catch(() => {
            tenantSelector
                .empty()
                .append(
                    $("<option>")
                        .val("")
                        .text(__("Unable to load clinics"))
                )
                .prop("disabled", true);

            frappe.msgprint({
                title: __("Unable to Load Clinics"),
                message: __("The clinic list could not be loaded."),
                indicator: "red",
            });
        });
};
