import frappe


@frappe.whitelist()
def get_tenant_analytics(tenant_name):
	if frappe.session.user == "Guest" or "System Manager" not in frappe.get_roles():
		frappe.throw("Only System Managers can view tenant analytics.", frappe.PermissionError)

	if not tenant_name:
		frappe.throw("Select a tenant.")

	tenant = frappe.get_doc("Clinify Tenant", tenant_name)
	tenant.check_permission("read")
	plan_details = (
		frappe.db.get_value(
			"Clinify Plan",
			tenant.plan,
			["plan_type", "billing_cycle"],
			as_dict=True,
		)
		if tenant.plan
		else {}
	) or {}

	usage = {}
	usage_available = True
	try:
		from clinify.clinify.doctype.clinify_tenant.clinify_tenant import get_tenant_usage

		response = get_tenant_usage(
			tenant_names=[tenant.name],
			include_storage=True,
			include_activity=True,
		)
		usage = (response.get("tenants") or {}).get(tenant.name) or {}
		usage_available = bool(usage)
		if not usage_available:
			frappe.logger("tenant_analytics").error(
				"Tenant usage response was empty for tenant %s", tenant.name
			)
	except Exception:
		frappe.logger("tenant_analytics").exception(
			"Could not load usage for tenant %s", tenant.name
		)
		usage_available = False

	activity = usage.get("activity_buckets", []) if usage_available else []
	return {
		"tenant": {
			"name": tenant.name,
			"tenant_id": tenant.tenant_id,
			"tenant_name": tenant.tenant_name,
			"clinic_logo": tenant.get("clinic_logo"),
			"administrator_name": tenant.administrator_name,
			"registered_phone": tenant.get("registered_phone"),
			"site_name": tenant.site_name,
			"administrator_email": tenant.administrator_email,
			"status": tenant.clinic_status,
			"last_login": usage.get("last_login") if usage_available else None,
			"last_activity": usage.get("last_activity") if usage_available else None,
			"storage_bytes": usage.get("storage_bytes") if usage_available else None,
			"storage_error": usage.get("storage_error") if usage_available else None,
			"active_days_30": (
				sum(1 for day in activity if day.get("active")) if usage_available else None
			),
			"plan": tenant.plan,
			"plan_type": plan_details.get("plan_type"),
			"billing_cycle": plan_details.get("billing_cycle"),
			"subscription_status": tenant.subscription_status,
			"subscription_end_date": tenant.subscription_end_date,
		},
		"activity": activity,
		"usage_available": usage_available,
	}
