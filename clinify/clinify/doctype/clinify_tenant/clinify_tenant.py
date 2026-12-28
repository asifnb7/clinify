# Copyright (c) 2026, Salniz Technologies and contributors
# For license information, please see license.txt

import json
import os
import re
import stat
from contextvars import copy_context
from datetime import timedelta
from pathlib import Path

import frappe
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate, now_datetime
from werkzeug.local import release_local


TENANT_ID_LOCK_NAME = "clinify_tenant_id_generation"


def _usable_datetime(value):
	if not value:
		return None

	try:
		return get_datetime(value)
	except (TypeError, ValueError):
		return None


def _activity_status(last_activity, last_login, today=None):
	activity = _usable_datetime(last_activity) or _usable_datetime(last_login)
	if not activity:
		return "Never Used", None

	age_days = max(0, ((today or now_datetime().date()) - activity.date()).days)
	if age_days <= 7:
		return "Active", age_days
	if age_days <= 30:
		return "At Risk", age_days
	return "Dormant", age_days


def _raise_walk_error(error):
	raise error


def _tenant_site_storage_bytes(site_name):
	if (
		not site_name
		or Path(site_name).name != site_name
		or "/" in site_name
		or "\\" in site_name
		or site_name in {".", ".."}
	):
		return None

	sites_root = Path(frappe.get_site_path("..")).resolve()
	site_path = sites_root / site_name
	if site_path.is_symlink():
		return None

	site_path = site_path.resolve()
	if site_path.parent != sites_root or not site_path.is_dir():
		return None

	total_bytes = 0
	for root, directories, files in os.walk(site_path, followlinks=False, onerror=_raise_walk_error):
		directories[:] = [
			directory for directory in directories if not (Path(root) / directory).is_symlink()
		]
		for filename in files:
			file_path = Path(root) / filename
			try:
				file_stat = file_path.stat(follow_symlinks=False)
			except FileNotFoundError:
				continue
			if stat.S_ISREG(file_stat.st_mode):
				total_bytes += file_stat.st_size

	return total_bytes


def _activity_log_login_days(user_names, start_datetime, login_counts_by_user=None):
	if not user_names or not frappe.db.exists("DocType", "Activity Log"):
		return {}

	user_placeholders = ", ".join(["%s"] * len(user_names))
	daily_logins = frappe.db.sql(
		f"""
		SELECT `user`, DATE(`creation`) AS login_date, COUNT(*) AS login_count
		FROM `tabActivity Log`
		WHERE `user` IN ({user_placeholders})
			AND `creation` >= %s
			AND `operation` = %s
			AND `status` = %s
		GROUP BY `user`, DATE(`creation`)
		""",
		(*user_names, start_datetime, "Login", "Success"),
		as_dict=True,
	)
	days_by_user = {}
	for login in daily_logins:
		login_date = login.get("login_date")
		user_name = login.get("user")
		if login_date and user_name:
			login_date = getdate(login_date)
			days_by_user.setdefault(user_name, set()).add(login_date)
			if login_counts_by_user is not None:
				login_counts_by_user.setdefault(user_name, {})[login_date] = int(
					login.get("login_count") or 0
				)
	return days_by_user


def _login_history_days(user_names, start_datetime, login_counts_by_user=None):
	if not user_names:
		return {}
	if not frappe.db.exists("DocType", "Login History"):
		return _activity_log_login_days(
			user_names,
			start_datetime,
			login_counts_by_user,
		)

	meta = frappe.get_meta("Login History")
	if not meta.has_field("user"):
		return {}

	timestamp_field = next(
		(
			fieldname
			for fieldname in ("login_time", "timestamp", "time", "creation")
			if fieldname == "creation" or meta.has_field(fieldname)
		),
		None,
	)
	if not timestamp_field:
		return {}

	status_field = meta.get_field("status")
	where_clauses = []
	query_values = []
	user_placeholders = ", ".join(["%s"] * len(user_names))
	where_clauses.append(f"`user` IN ({user_placeholders})")
	query_values.extend(user_names)
	where_clauses.append(f"`{timestamp_field}` >= %s")
	query_values.append(start_datetime)
	if status_field and status_field.options:
		success_options = [
			option
			for option in (status_field.options or "").splitlines()
			if option.strip().lower() in {"success", "successful", "logged in"}
		]
		if not success_options:
			return {}
		status_placeholders = ", ".join(["%s"] * len(success_options))
		where_clauses.append(f"`status` IN ({status_placeholders})")
		query_values.extend(success_options)

	daily_logins = frappe.db.sql(
		f"""
		SELECT `user`, DATE(`{timestamp_field}`) AS login_date, COUNT(*) AS login_count
		FROM `tabLogin History`
		WHERE {" AND ".join(where_clauses)}
		GROUP BY `user`, DATE(`{timestamp_field}`)
		""",
		tuple(query_values),
		as_dict=True,
	)
	days_by_user = {}
	for login in daily_logins:
		login_date = login.get("login_date")
		user_name = login.get("user")
		if login_date and user_name:
			login_date = getdate(login_date)
			days_by_user.setdefault(user_name, set()).add(login_date)
			if login_counts_by_user is not None:
				login_counts_by_user.setdefault(user_name, {})[login_date] = int(
					login.get("login_count") or 0
				)
	return days_by_user


def _tenant_site_usage(site_name, administrator_email, start_datetime, include_activity):
	original_site = frappe.local.site
	sites_path = frappe.local.sites_path
	site_name = (site_name or "").strip()

	if (
		not site_name
		or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", site_name)
		or site_name.lower() == (original_site or "").strip().lower()
	):
		frappe.throw("Invalid tenant site for usage lookup.")

	site_path = Path(sites_path) / site_name
	if not site_path.is_dir():
		frappe.logger("clinify_tenant_usage").warning(
			"Tenant site directory is unavailable: %s",
			site_name,
		)
		return {
			"user": None,
			"login_days": set(),
			"login_counts": {},
			"site_error": "unavailable",
		}

	return copy_context().run(
		_tenant_site_usage_in_context,
		site_name,
		administrator_email,
		start_datetime,
		include_activity,
		sites_path,
	)


def _tenant_site_usage_in_context(
	site_name, administrator_email, start_datetime, include_activity, sites_path
):
	release_local(frappe.local)
	frappe.local.request = None
	frappe.local.job = None
	frappe.local.db = None

	try:
		frappe.init(site=site_name, sites_path=sites_path)
		frappe.connect()

		user = None
		email = (administrator_email or "").strip()
		if email:
			user = frappe.db.get_value(
				"User",
				{
					"email": email,
					"enabled": 1,
					"user_type": "System User",
				},
				["name", "email", "last_login", "last_active"],
				as_dict=True,
			)

		login_counts_by_user = {}
		login_days = (
			_login_history_days(
				[user.name],
				start_datetime,
				login_counts_by_user,
			)
			if include_activity and user
			else {}
		)
		return {
			"user": user,
			"login_days": login_days.get(user.name, set()) if user else set(),
			"login_counts": login_counts_by_user.get(user.name, {}) if user else {},
		}
	finally:
		frappe.destroy()


@frappe.whitelist()
def get_tenant_usage(tenant_names=None, include_storage=False, include_activity=False):
	if "System Manager" not in frappe.get_roles():
		frappe.throw("Only System Managers can view tenant usage.", frappe.PermissionError)

	if isinstance(tenant_names, str):
		try:
			tenant_names = json.loads(tenant_names)
		except (TypeError, json.JSONDecodeError):
			frappe.throw("Invalid tenant selection.")

	if not isinstance(tenant_names, list) or len(tenant_names) > 100:
		frappe.throw("Select up to 100 tenants at a time.")

	tenant_names = list(dict.fromkeys(str(name) for name in tenant_names if name))
	if not tenant_names:
		return {"tenants": {}}

	tenants = frappe.get_all(
		"Clinify Tenant",
		filters={"name": ["in", tenant_names]},
		fields=["name", "site_name", "administrator_email"],
		limit_page_length=100,
	)
	now = now_datetime()
	today = now.date()
	start_date = today - timedelta(days=29)
	start_datetime = f"{start_date.isoformat()} 00:00:00"
	results = {}

	for tenant in tenants:
		site_usage = _tenant_site_usage(
			tenant.site_name,
			tenant.administrator_email,
			start_datetime,
			include_activity,
		)
		user = site_usage["user"]
		last_login = _usable_datetime(user.last_login) if user else None
		last_active = _usable_datetime(user.last_active) if user else None
		activity_signal = last_active or last_login
		status, age_days = _activity_status(last_active, last_login, today)
		activity_dates = site_usage["login_days"]
		login_counts = site_usage.get("login_counts", {})

		item = {
			"last_login": str(last_login) if last_login else None,
			"last_activity": str(activity_signal) if activity_signal else None,
			"activity_age_days": age_days,
			"status": status,
			"activity_buckets": (
				[
					{
						"date": (start_date + timedelta(days=offset)).isoformat(),
						"active": (start_date + timedelta(days=offset)) in activity_dates,
						"successful_login_count": login_counts.get(
							start_date + timedelta(days=offset), 0
						),
					}
					for offset in range(30)
				]
				if include_activity
				else []
			),
		}

		if include_storage:
			try:
				item["storage_bytes"] = _tenant_site_storage_bytes(tenant.site_name)
				item["storage_error"] = None
			except OSError:
				frappe.logger("clinify_tenant_usage").warning(
					"Could not calculate storage for tenant site %s", tenant.site_name
				)
				item["storage_bytes"] = None
				item["storage_error"] = "unavailable"

		results[tenant.name] = item

	return {"tenants": results}


def _clinic_abbreviation(tenant_name):
    """
    Generate a deterministic three-letter clinic abbreviation.

    Examples:
        Riyaz Dental Clinic -> RDC
        Riyaz Clinic        -> RCX
        Riyaz               -> RXX
    """

    words = re.findall(r"[A-Za-z0-9]+", str(tenant_name or "").upper())

    if not words:
        return "XXX"

    letters = []

    for word in words:
        if word:
            letters.append(word[0])

    if len(letters) >= 3:
        abbreviation = "".join(letters[:3])
    elif len(letters) == 2:
        abbreviation = letters[0] + letters[1] + "X"
    else:
        abbreviation = letters[0] + "XX"

    return abbreviation[:3]


def _next_monthly_sequence(subscription_start_date):
    """
    Return the next successful clinic sequence for the subscription month.

    Tenant IDs already issued for the same month are inspected.
    A database advisory lock prevents concurrent provisioning requests
    from receiving the same sequence number.
    """

    start_date = getdate(subscription_start_date)

    lock_acquired = frappe.db.sql(
        "SELECT GET_LOCK(%s, 15)",
        (TENANT_ID_LOCK_NAME,),
    )[0][0]

    if lock_acquired != 1:
        frappe.throw(
            "Could not acquire the Tenant ID generation lock. "
            "Please try provisioning again."
        )

    try:
        year = start_date.year
        month = start_date.month

        highest_sequence = frappe.db.sql(
            """
            SELECT COALESCE(
                MAX(CAST(SUBSTRING(tenant_id, 2, 2) AS UNSIGNED)),
                0
            )
            FROM `tabClinify Tenant`
            WHERE tenant_id IS NOT NULL
              AND tenant_id != ''
              AND SUBSTRING(tenant_id, 7, 2) = LPAD(%s, 2, '0')
              AND RIGHT(tenant_id, 2) = LPAD(%s, 2, '0')
            """,
            (month, year % 100),
        )[0][0]

        sequence = int(highest_sequence) + 1

        if sequence > 99:
            frappe.throw(
                "The monthly Tenant ID sequence has reached 99. "
                "A new Tenant ID cannot be generated."
            )

        return sequence

    finally:
        frappe.db.sql(
            "SELECT RELEASE_LOCK(%s)",
            (TENANT_ID_LOCK_NAME,),
        )


def generate_tenant_id(tenant_name, subscription_start_date):
    """
    Generate the Clinify business Tenant ID.

    Format:
        CMMXXXNNYY

    Example:
        C01RDC0926
    """

    start_date = getdate(subscription_start_date)
    sequence = _next_monthly_sequence(start_date)

    abbreviation = _clinic_abbreviation(tenant_name)

    tenant_id = "C{:02d}{}{:02d}{:02d}".format(
        sequence,
        abbreviation,
        start_date.month,
        start_date.year % 100,
    )

    if frappe.db.exists(
        "Clinify Tenant",
        {"tenant_id": tenant_id},
    ):
        frappe.throw(
            "Generated Tenant ID already exists: {}".format(
                tenant_id
            )
        )

    return tenant_id


class ClinifyTenant(Document):
	def validate(self):
		footer_modes = {"None", "Powered by Clovel", "Custom Message", "Custom"}
		footer_alignments = {"Left", "Center", "Right"}

		for prefix, title in (("print_footer", "Prescription"), ("invoice_footer", "Invoice")):
			mode_field = "{}_mode".format(prefix)
			if not self.get(mode_field):
				self.set(mode_field, "Powered by Clovel")
			elif self.get(mode_field) in {"Powered by Clinify", "Powered by Clinue"}:
				self.set(mode_field, "Powered by Clovel")
			elif self.get(mode_field) not in footer_modes:
				frappe.throw("Select a valid {} Footer Type.".format(title))
			elif self.get(mode_field) == "Custom":
				self.set(mode_field, "Custom Message")

			text_field = "{}_text".format(prefix)
			if self.get(text_field) is None:
				self.set(text_field, "Powered by Clovel")
			elif self.get(text_field) in {"Powered by Clinify", "Powered by Clinue"}:
				self.set(text_field, "Powered by Clovel")

			alignment_field = "{}_alignment".format(prefix)
			if not self.get(alignment_field):
				self.set(alignment_field, "Center")
			elif self.get(alignment_field) not in footer_alignments:
				frappe.throw("Select a valid {} Footer Alignment.".format(title))

	def on_update(self):
		footer_fields = (
			"print_footer_mode",
			"print_footer_text",
			"print_footer_alignment",
			"print_footer_bold",
			"show_footer_on_prescription",
			"invoice_footer_mode",
			"invoice_footer_text",
			"invoice_footer_alignment",
			"invoice_footer_bold",
			"show_footer_on_invoice",
		)
		if not any(self.has_value_changed(field) for field in footer_fields):
			return

		from clinify.saas.orchestrator import _sync_tenant_print_footer_config

		_sync_tenant_print_footer_config(self)
