// Copyright (c) 2026, Salniz Technologies and contributors
// For license information, please see license.txt

const tenantSlug = (value) => (value || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "");
const updateTenantIdentifiers = (frm) => { const slug = tenantSlug(frm.doc.tenant_name); if (!slug) return; frm.set_value("tenant_code", slug.toUpperCase().slice(0, 50)); frm.set_value(
    "site_name",
    `${slug.slice(0, 90)}${window.location.hostname.endsWith(".localhost") ? ".localhost" : ".salniz.com"}`
); };
const updateSubscriptionEndDate = (frm) => { if (!frm.doc.plan) return; frappe.db.get_value("Clinify Plan", frm.doc.plan, "billing_cycle").then((r) => { const cycle = r.message && r.message.billing_cycle; if (!cycle) return; const d = frappe.datetime.str_to_obj(frappe.datetime.get_today()); if (cycle === "Monthly") d.setMonth(d.getMonth() + 1); else if (cycle === "Quarterly") d.setMonth(d.getMonth() + 3); else if (cycle === "Yearly") d.setFullYear(d.getFullYear() + 1); else return; d.setDate(d.getDate() - 1); frm.set_value("subscription_end_date", frappe.datetime.obj_to_str(d)); }); };
const refresh_footer_messages = (frm) => {
 frm.toggle_display("print_footer_text", frm.doc.print_footer_mode === "Custom Message");
 frm.toggle_display("invoice_footer_text", frm.doc.invoice_footer_mode === "Custom Message");
};
const escapeTenantHtml = (value) => frappe.utils.escape_html(value == null ? "" : String(value));
const formatTenantStorage = (bytes) => {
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
const formatTenantDateTime = (value) => value ? frappe.datetime.str_to_user(value) : __("Never");
const showTenantUsageError = (frm) => {
 frm.__tenant_usage_loaded_for = null;
 const message = __("Tenant usage and activity could not be loaded. Refresh the form to try again.");
 if (frm.fields_dict.tenant_usage) {
  frm.fields_dict.tenant_usage.$wrapper.html(`<p class="text-muted">${escapeTenantHtml(message)}</p>`);
 }
 if (frm.fields_dict.tenant_activity) {
  frm.fields_dict.tenant_activity.$wrapper.html(`<p class="text-muted">${escapeTenantHtml(message)}</p>`);
 }
 frappe.msgprint({title: __("Tenant Usage Unavailable"), message, indicator: "red"});
};
const loadTenantUsage = (frm) => {
 if (frm.is_new() || frm.__tenant_usage_loaded_for === frm.doc.name) return;
 frm.__tenant_usage_loaded_for = frm.doc.name;
 frappe.call({
  method: "clinify.clinify.doctype.clinify_tenant.clinify_tenant.get_tenant_usage",
  args: {
   tenant_names: JSON.stringify([frm.doc.name]),
   include_storage: true,
   include_activity: true
  }
 }).then((response) => {
  const usage = response.message && response.message.tenants && response.message.tenants[frm.doc.name];
  if (!usage) {
   showTenantUsageError(frm);
   return;
  }
  const age = usage.activity_age_days == null ? "" : ` · ${usage.activity_age_days}d ago`;
  const status = usage.status || __("Never Used");
  const statusStyle = {
   Active: {color: "green", icon: "🟢"},
   "At Risk": {color: "orange", icon: "🟠"},
   Dormant: {color: "red", icon: "🔴"},
   "Never Used": {color: "gray", icon: "⚪"}
  }[status] || {color: "gray", icon: "⚪"};
  const statusMarkup = `<span class="indicator-pill ${statusStyle.color}">${statusStyle.icon} ${escapeTenantHtml(`${status}${age}`)}</span>`;
  const lastActivity = usage.last_activity
   ? `${formatTenantDateTime(usage.last_activity)}${age}`
   : __("Never");
  const usageRows = [
   {label: __("Storage Used"), value: formatTenantStorage(usage.storage_bytes)},
   {label: __("Last Login"), value: formatTenantDateTime(usage.last_login)},
   {label: __("Last Activity"), value: lastActivity},
   {label: __("Status"), value: statusMarkup, isHtml: true}
  ];
  const usageMarkup = `<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px">
   ${usageRows.map(({label, value, isHtml}) => `<div style="padding:12px;border:1px solid var(--border-color);border-radius:8px">
    <div class="text-muted small">${escapeTenantHtml(label)}</div>
    <div style="font-weight:600;margin-top:4px">${isHtml ? value : escapeTenantHtml(value)}</div>
   </div>`).join("")}
  </div>`;
  frm.fields_dict.tenant_usage.$wrapper.html(usageMarkup);

  const buckets = usage.activity_buckets || [];
  const activeDays = buckets.filter((bucket) => bucket.active).length;
  const bars = buckets.map((bucket) => {
   const label = `${bucket.date}: ${bucket.active ? __("Login recorded") : __("No login recorded")}`;
   return `<span title="${escapeTenantHtml(label)}" aria-label="${escapeTenantHtml(label)}"
    style="display:block;align-self:end;height:${bucket.active ? 28 : 8}px;background:${bucket.active ? "var(--green-500, #22a06b)" : "var(--gray-300, #d1d5db)"};border-radius:3px 3px 0 0"></span>`;
  }).join("");
  frm.fields_dict.tenant_activity.$wrapper.html(`
   <div aria-label="${escapeTenantHtml(__("Daily login activity over the last 30 days"))}"
    style="display:grid;grid-template-columns:repeat(30,minmax(0,1fr));align-items:end;gap:3px;height:34px">
    ${bars}
   </div>
   <div style="margin-top:10px;font-weight:600">${escapeTenantHtml(__("Active days: {0} / 30", [activeDays]))}</div>
  `);
 }).catch(() => showTenantUsageError(frm));
};
frappe.ui.form.on("Clinify Tenant", {
 tenant_name(frm) { if (frm.is_new()) updateTenantIdentifiers(frm); },
 plan(frm) { if (frm.is_new()) updateSubscriptionEndDate(frm); },
 refresh(frm) {
  frm.set_df_property("tenant_code", "read_only", 1); frm.set_df_property("site_name", "read_only", 1);
  refresh_footer_messages(frm);
  loadTenantUsage(frm);
  if (frm.is_new() && frm.doc.tenant_name) updateTenantIdentifiers(frm);
  if (frm.is_new() && frm.doc.plan && !frm.doc.subscription_end_date) updateSubscriptionEndDate(frm);
  if (!frm.doc.__islocal && ["Pending", "Failed"].includes(frm.doc.provisioning_status) && frappe.user.has_role("System Manager")) {
   frm.add_custom_button(
    frm.doc.provisioning_status === "Failed" ? __("Retry Provisioning") : __("Provision Tenant"),
    () => {
    const required_fields = ["tenant_name", "administrator_email", "plan"];
    const missing = required_fields.filter((fieldname) => !frm.doc[fieldname]);
    if (missing.length) { frappe.msgprint({title: __("Missing Information"), message: __("Please complete all required tenant fields before provisioning."), indicator: "orange"}); return; }
    frappe.prompt([{fieldname: "administrator_password", fieldtype: "Password", label: __("Administrator Password"), reqd: 1}], (values) => {
     frappe.confirm(__("Create the tenant site and provision this clinic now?"), () => {
      frappe.call({method: "clinify.saas.provisioning.provision_tenant_from_ui", args: {tenant_name: frm.doc.tenant_name, tenant_code: frm.doc.tenant_code, site_name: frm.doc.site_name, administrator_email: frm.doc.administrator_email, administrator_password: values.administrator_password, administrator_name: frm.doc.administrator_name, plan: frm.doc.plan, subscription_end_date: frm.doc.subscription_end_date, domain: frm.doc.domain, contact_person: frm.doc.contact_person, registered_phone: frm.doc.registered_phone, registered_email: frm.doc.registered_email, address_line_1: frm.doc.address_line_1, address_line_2: frm.doc.address_line_2, registered_city: frm.doc.registered_city, registered_state: frm.doc.registered_state, postal_code: frm.doc.postal_code, registered_country: frm.doc.registered_country}, freeze: true, freeze_message: __("Provisioning tenant. Please wait..."), callback: (response) => {
       if (response.message && response.message.success) {
        if (response.message.queued) {
         frappe.show_alert({
          message: __("Tenant provisioning has been queued. The tenant will be available when provisioning completes."),
          indicator: "blue"
         });
        } else {
         frappe.show_alert({
          message: __("Tenant provisioned successfully."),
          indicator: "green"
         });
        }
        if (response.message.tenant) {
         frappe.set_route("Form", "Clinify Tenant", response.message.tenant);
        }
       }
      }});
     });
    }, __("Provision Tenant"), __("Provision"));
   });
  }
 },
 print_footer_mode(frm) { refresh_footer_messages(frm); },
 invoice_footer_mode(frm) { refresh_footer_messages(frm); }
});
