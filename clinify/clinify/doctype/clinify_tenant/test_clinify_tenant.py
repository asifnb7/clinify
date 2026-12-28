# Copyright (c) 2026, Salniz Technologies and Contributors
# See license.txt

from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock, patch

import frappe
from frappe.exceptions import ValidationError
from frappe.tests.utils import FrappeTestCase
from werkzeug.local import Local, release_local


class TestClinifyTenant(FrappeTestCase):
	def test_usage_status_boundaries_and_login_fallback(self):
		from clinify.clinify.doctype.clinify_tenant.clinify_tenant import _activity_status

		today = datetime(2026, 12, 26).date()
		for age, expected in ((7, "Active"), (8, "At Risk"), (30, "At Risk"), (31, "Dormant")):
			last_activity = datetime(2026, 12, 26) - timedelta(days=age)
			self.assertEqual(_activity_status(last_activity, None, today), (expected, age))

		last_login = datetime(2026, 12, 26) - timedelta(days=8)
		self.assertEqual(_activity_status(None, last_login, today), ("At Risk", 8))
		self.assertEqual(_activity_status(None, None, today), ("Never Used", None))

	def test_tenant_usage_reads_tenant_user_and_restores_control_context(self):
		from clinify.clinify.doctype.clinify_tenant import clinify_tenant

		users = {
			"admin-a@example.com": SimpleNamespace(
				name="admin-a@example.com",
				email="admin-a@example.com",
				last_login=datetime(2026, 12, 25),
				last_active=None,
			),
			"admin-b@example.com": SimpleNamespace(
				name="admin-b@example.com",
				email="admin-b@example.com",
				last_login=datetime(2026, 12, 26),
				last_active=None,
			),
		}
		tenant_dbs = {
			"tenant-a.localhost": SimpleNamespace(
				get_value=Mock(return_value=users["admin-a@example.com"])
			),
			"tenant-b.localhost": SimpleNamespace(
				get_value=Mock(return_value=users["admin-b@example.com"])
			),
		}
		control_conf = object()
		control_request = object()
		control_response = object()
		control_session = object()
		control_site_path = object()
		original_db = object()
		destroyed_sites = []

		class FakeFrappe:
			def __init__(self):
				self.local = Local()
				self.local.site = "control.localhost"
				self.local.sites_path = "/bench/sites"
				self.local.site_path = control_site_path
				self.local.conf = control_conf
				self.local.db = original_db
				self.local.request = control_request
				self.local.response = control_response
				self.local.session = control_session
				self.local.user = "manager@example.com"
				self.local.initialised = True

			@property
			def db(self):
				return self.local.db

			def init(self, site, sites_path):
				self.local.site = site
				self.local.sites_path = sites_path
				self.local.site_path = f"{sites_path}/{site}"
				self.local.conf = {"site": site}
				self.local.initialised = True

			def connect(self):
				self.local.db = tenant_dbs[self.local.site]

			def destroy(self):
				destroyed_sites.append(self.local.site)
				release_local(self.local)

		fake_frappe = FakeFrappe()
		login_counts = {
			"admin-a@example.com": {datetime(2026, 12, 25).date(): 2},
			"admin-b@example.com": {datetime(2026, 12, 26).date(): 1},
		}

		def login_history(user_names, start_datetime, counts_by_user):
			user_name = user_names[0]
			counts_by_user[user_name] = login_counts[user_name]
			return {user_name: set(login_counts[user_name])}

		with (
			patch.object(clinify_tenant, "frappe", fake_frappe),
			patch.object(clinify_tenant.Path, "is_dir", return_value=True),
			patch.object(
				clinify_tenant,
				"_login_history_days",
				side_effect=login_history,
			) as history,
		):
			result_a = clinify_tenant._tenant_site_usage(
				"tenant-a.localhost",
				"admin-a@example.com",
				"2026-11-27 00:00:00",
				include_activity=True,
			)
			result_b = clinify_tenant._tenant_site_usage(
				"tenant-b.localhost",
				"admin-b@example.com",
				"2026-11-27 00:00:00",
				include_activity=True,
			)

		tenant_dbs["tenant-a.localhost"].get_value.assert_called_once_with(
			"User",
			{"email": "admin-a@example.com", "enabled": 1, "user_type": "System User"},
			["name", "email", "last_login", "last_active"],
			as_dict=True,
		)
		tenant_dbs["tenant-b.localhost"].get_value.assert_called_once_with(
			"User",
			{"email": "admin-b@example.com", "enabled": 1, "user_type": "System User"},
			["name", "email", "last_login", "last_active"],
			as_dict=True,
		)
		self.assertEqual(
			history.call_args_list[0].args[:2],
			(["admin-a@example.com"], "2026-11-27 00:00:00"),
		)
		self.assertEqual(
			history.call_args_list[1].args[:2],
			(["admin-b@example.com"], "2026-11-27 00:00:00"),
		)
		self.assertIs(result_a["user"], users["admin-a@example.com"])
		self.assertEqual(
			result_a["login_days"],
			set(login_counts["admin-a@example.com"]),
		)
		self.assertEqual(result_a["login_counts"], login_counts["admin-a@example.com"])
		self.assertIs(result_b["user"], users["admin-b@example.com"])
		self.assertEqual(
			result_b["login_days"],
			set(login_counts["admin-b@example.com"]),
		)
		self.assertEqual(result_b["login_counts"], login_counts["admin-b@example.com"])
		self.assertEqual(destroyed_sites, ["tenant-a.localhost", "tenant-b.localhost"])
		self.assertEqual(fake_frappe.local.site, "control.localhost")
		self.assertEqual(fake_frappe.local.sites_path, "/bench/sites")
		self.assertIs(fake_frappe.local.site_path, control_site_path)
		self.assertIs(fake_frappe.local.conf, control_conf)
		self.assertIs(fake_frappe.local.db, original_db)
		self.assertIs(fake_frappe.local.request, control_request)
		self.assertIs(fake_frappe.local.response, control_response)
		self.assertIs(fake_frappe.local.session, control_session)
		self.assertEqual(fake_frappe.local.user, "manager@example.com")
		self.assertTrue(fake_frappe.local.initialised)

	def test_tenant_usage_preserves_control_context_when_lookup_raises(self):
		from clinify.clinify.doctype.clinify_tenant import clinify_tenant

		tenant_db = SimpleNamespace(get_value=Mock(side_effect=RuntimeError("tenant unavailable")))
		original_db = object()
		control_conf = object()
		control_request = object()

		class FakeFrappe:
			def __init__(self):
				self.local = Local()
				self.local.site = "control.localhost"
				self.local.sites_path = "/bench/sites"
				self.local.conf = control_conf
				self.local.db = original_db
				self.local.request = control_request
				self.local.job = None
				self.local.initialised = True

			@property
			def db(self):
				return self.local.db

			def init(self, site, sites_path):
				self.local.site = site
				self.local.sites_path = sites_path
				self.local.conf = {"site": site}
				self.local.initialised = True

			def connect(self):
				self.local.db = tenant_db

			def destroy(self):
				release_local(self.local)

		fake_frappe = FakeFrappe()
		with (
			patch.object(clinify_tenant, "frappe", fake_frappe),
			patch.object(clinify_tenant.Path, "is_dir", return_value=True),
		):
			with self.assertRaisesRegex(RuntimeError, "tenant unavailable"):
				clinify_tenant._tenant_site_usage(
					"tenant.localhost",
					"admin@example.com",
					"2026-11-27 00:00:00",
					include_activity=False,
				)

		self.assertEqual(fake_frappe.local.site, "control.localhost")
		self.assertEqual(fake_frappe.local.sites_path, "/bench/sites")
		self.assertIs(fake_frappe.local.conf, control_conf)
		self.assertIs(fake_frappe.local.db, original_db)
		self.assertIs(fake_frappe.local.request, control_request)
		self.assertTrue(fake_frappe.local.initialised)

	def test_login_history_is_grouped_into_tenant_daily_buckets(self):
		from clinify.clinify.doctype.clinify_tenant import clinify_tenant

		login_date = datetime(2026, 12, 25).date()
		db = SimpleNamespace(
			exists=Mock(return_value=True),
			sql=Mock(
				return_value=[
					{
						"user": "admin@example.com",
						"login_date": login_date,
						"login_count": 2,
					}
				]
			),
		)
		meta = SimpleNamespace(
			has_field=lambda fieldname: fieldname in {"user", "login_time", "status"},
			get_field=lambda fieldname: (
				SimpleNamespace(options="Success\nFailure") if fieldname == "status" else None
			),
		)
		fake_frappe = SimpleNamespace(db=db, get_meta=Mock(return_value=meta))

		with patch.object(clinify_tenant, "frappe", fake_frappe):
			login_counts = {}
			result = clinify_tenant._login_history_days(
				["admin@example.com"],
				"2026-11-27 00:00:00",
				login_counts,
			)

		query, values = db.sql.call_args.args
		self.assertIn("DATE(`login_time`)", query)
		self.assertIn("GROUP BY `user`, DATE(`login_time`)", query)
		self.assertEqual(
			values,
			("admin@example.com", "2026-11-27 00:00:00", "Success"),
		)
		self.assertEqual(result, {"admin@example.com": {login_date}})
		self.assertEqual(login_counts, {"admin@example.com": {login_date: 2}})

	def test_activity_log_is_used_when_login_history_is_unavailable(self):
		from clinify.clinify.doctype.clinify_tenant import clinify_tenant

		login_date = datetime(2026, 12, 25).date()
		db = SimpleNamespace(
			exists=Mock(side_effect=[False, True]),
			sql=Mock(
				return_value=[
					{
						"user": "admin@example.com",
						"login_date": login_date,
						"login_count": 3,
					}
				]
			),
		)

		with patch.object(clinify_tenant, "frappe", SimpleNamespace(db=db)):
			login_counts = {}
			result = clinify_tenant._login_history_days(
				["admin@example.com"],
				"2026-11-27 00:00:00",
				login_counts,
			)

		query, values = db.sql.call_args.args
		self.assertIn("FROM `tabActivity Log`", query)
		self.assertIn("COUNT(*) AS login_count", query)
		self.assertIn("`operation` = %s", query)
		self.assertIn("`status` = %s", query)
		self.assertEqual(
			values,
			("admin@example.com", "2026-11-27 00:00:00", "Login", "Success"),
		)
		self.assertEqual(result, {"admin@example.com": {login_date}})
		self.assertEqual(login_counts, {"admin@example.com": {login_date: 3}})

	def test_usage_buckets_include_successful_login_counts(self):
		from clinify.clinify.doctype.clinify_tenant import clinify_tenant

		login_dates = {
			datetime(2026, 12, day).date(): count
			for day, count in ((24, 12), (25, 4), (26, 1))
		}
		fake_frappe = SimpleNamespace(
			get_roles=Mock(return_value=["System Manager"]),
			get_all=Mock(
				return_value=[
					SimpleNamespace(
						name="tenant-a",
						site_name="tenant-a.localhost",
						administrator_email="admin@example.com",
					)
				]
			),
		)
		site_usage = {
			"user": SimpleNamespace(
				last_login=datetime(2026, 12, 26),
				last_active=datetime(2026, 12, 26),
			),
			"login_days": set(login_dates),
			"login_counts": login_dates,
		}

		with (
			patch.object(clinify_tenant, "frappe", fake_frappe),
			patch.object(clinify_tenant, "now_datetime", return_value=datetime(2026, 12, 27)),
			patch.object(clinify_tenant, "_tenant_site_usage", return_value=site_usage),
		):
			result = clinify_tenant.get_tenant_usage(
				tenant_names=["tenant-a"],
				include_activity=True,
			)

		buckets = result["tenants"]["tenant-a"]["activity_buckets"]
		active_buckets = [bucket for bucket in buckets if bucket["active"]]
		inactive_bucket = next(bucket for bucket in buckets if bucket["date"] == "2026-12-23")
		self.assertEqual(len(active_buckets), 3)
		self.assertEqual(
			{
				bucket["date"]: bucket["successful_login_count"]
				for bucket in active_buckets
			},
			{
				"2026-12-24": 12,
				"2026-12-25": 4,
				"2026-12-26": 1,
			},
		)
		self.assertFalse(inactive_bucket["active"])
		self.assertEqual(inactive_bucket["successful_login_count"], 0)

	def test_print_footer_fields_are_available_with_safe_defaults(self):
		meta = frappe.get_meta("Clinify Tenant")
		self.assertEqual(meta.get_field("print_footer_mode").default, "Powered by Clovel")
		self.assertEqual(meta.get_field("print_footer_text").default, "Powered by Clovel")
		self.assertEqual(meta.get_field("print_footer_alignment").default, "Center")
		self.assertEqual(int(meta.get_field("print_footer_bold").default), 1)
		self.assertEqual(int(meta.get_field("show_footer_on_prescription").default), 1)
		self.assertEqual(int(meta.get_field("show_footer_on_invoice").default), 1)
		self.assertEqual(meta.get_field("print_footer_section").label, "Prescription Footer")
		self.assertEqual(meta.get_field("show_footer_on_prescription").label, "Enable Prescription Footer")
		self.assertEqual(meta.get_field("print_footer_mode").label, "Prescription Footer Type")
		self.assertEqual(meta.get_field("print_footer_mode").options.splitlines(), ["None", "Powered by Clovel", "Custom Message"])
		self.assertEqual(meta.get_field("print_footer_text").label, "Prescription Footer Message")
		self.assertEqual(meta.get_field("invoice_footer_section").label, "Invoice Footer")
		self.assertEqual(meta.get_field("invoice_footer_mode").label, "Invoice Footer Type")
		self.assertEqual(meta.get_field("invoice_footer_mode").options.splitlines(), ["None", "Powered by Clovel", "Custom Message"])
		self.assertEqual(meta.get_field("invoice_footer_text").label, "Invoice Footer Message")
		self.assertEqual(meta.get_field("invoice_footer_alignment").default, "Center")
		self.assertEqual(int(meta.get_field("invoice_footer_bold").default), 1)

	def test_legacy_platform_footer_values_are_rebranded(self):
		from clinify.clinify.doctype.clinify_tenant.clinify_tenant import ClinifyTenant

		doc = ClinifyTenant({
			"doctype": "Clinify Tenant",
			"print_footer_mode": "Powered by Clinify",
			"print_footer_text": "Powered by Clinify",
		})
		doc.validate()

		self.assertEqual(doc.print_footer_mode, "Powered by Clovel")
		self.assertEqual(doc.print_footer_text, "Powered by Clovel")

		legacy_doc = ClinifyTenant({
			"doctype": "Clinify Tenant",
			"print_footer_mode": "Powered by Clinue",
			"print_footer_text": "Powered by Clinue",
		})
		legacy_doc.validate()

		self.assertEqual(legacy_doc.print_footer_mode, "Powered by Clovel")
		self.assertEqual(legacy_doc.print_footer_text, "Powered by Clovel")

	def test_control_plane_footer_fields_use_existing_admin_permission(self):
		meta = frappe.get_meta("Clinify Tenant")
		self.assertTrue(
			any(permission.role == "System Manager" and permission.write for permission in meta.permissions)
		)
		self.assertFalse(
			any(permission.role == "Clinify Clinic Admin" and permission.write for permission in meta.permissions)
		)

	def test_invalid_footer_mode_and_alignment_are_rejected(self):
		from clinify.clinify.doctype.clinify_tenant.clinify_tenant import ClinifyTenant

		doc = ClinifyTenant({"doctype": "Clinify Tenant", "print_footer_mode": "Injected"})
		with self.assertRaises(ValidationError):
			doc.validate()

		doc = ClinifyTenant({"doctype": "Clinify Tenant", "print_footer_alignment": "right; color:red"})
		with self.assertRaises(ValidationError):
			doc.validate()
