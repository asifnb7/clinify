import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from frappe.auth import LoginManager

from clinify.saas import sso


def tenant(**changes):
    values = {"name": "TENANT-1", "tenant_code": "CLINIC1", "site_name": "clinic1.salniz.com", "domain": "clinic1.salniz.com", "administrator_email": "admin@example.test", "provisioning_status": "Ready", "subscription_status": "Active", "subscription_end_date": "2099-01-01", "enabled": 1, "clinic_status": "Active"}
    values.update(changes)
    return SimpleNamespace(**values)


class TestClinifySso(unittest.TestCase):
    def test_bootinfo_marks_control_site_from_server_context(self):
        bootinfo = {}

        with patch.object(sso, "_is_control_site", return_value=True):
            sso.extend_bootinfo(bootinfo)

        self.assertIs(bootinfo["clinify_is_control_site"], True)

        bootinfo = {}
        with patch.object(sso, "_is_control_site", return_value=False):
            sso.extend_bootinfo(bootinfo)

        self.assertIs(bootinfo["clinify_is_control_site"], False)

    def test_tenant_state_and_destination_are_rejected(self):
        with patch.object(sso, "today", return_value="2026-01-01"):
            for changes in ({"enabled": 0}, {"clinic_status": "Inactive"}, {"provisioning_status": "Pending"}, {"subscription_status": "Expired"}, {"subscription_end_date": None}, {"domain": "evil.example"}, {"site_name": "other.salniz.com"}):
                with self.assertRaises(RuntimeError):
                    sso._validate_tenant(tenant(**changes))

    def test_exactly_one_tenant_is_required(self):
        with patch.object(sso.frappe, "get_all", return_value=[]):
            with self.assertRaises(RuntimeError): sso._tenant_for_user("admin@example.test")
        with patch.object(sso.frappe, "get_all", return_value=[tenant(), tenant(name="TENANT-2")]):
            with self.assertRaises(RuntimeError): sso._tenant_for_user("admin@example.test")
        with patch.object(sso.frappe, "get_all", return_value=[tenant()]), patch.object(sso, "today", return_value="2026-01-01"), patch.object(sso, "_setting", return_value=None):
            self.assertEqual(sso._tenant_for_user("admin@example.test").name, "TENANT-1")

    def test_assertion_rejects_expiry_tampering_and_malformed_input(self):
        payload = {"aud": "clinic1.salniz.com|clinic1.salniz.com", "domain": "clinic1.salniz.com", "exp": int(time.time()) + 60, "nonce": "n", "site": "clinic1.salniz.com", "tenant": "TENANT-1", "user": "admin@example.test", "sid": "s"}
        with patch.object(sso, "_secret", return_value=b"test-secret"):
            assertion = sso._encode(payload)
            self.assertEqual(sso._decode(assertion), payload)
            tampered_signature_char = "0" if assertion[-1] != "0" else "1"
            tampered_assertion = assertion[:-1] + tampered_signature_char
            for value in (tampered_assertion, "***.signature", "__8.signature", "not-an-assertion"):
                with self.assertRaises(RuntimeError): sso._decode(value)
            payload["exp"] = int(time.time()) - 1
            with self.assertRaises(RuntimeError): sso._decode(sso._encode(payload))

    def test_https_and_open_redirect_policy(self):
        with patch.object(sso, "_setting", side_effect=lambda key: {"CLINIFY_CONTROL_URL": "http://control.example"}.get(key)):
            with self.assertRaises(RuntimeError):
                sso._control_url()
        with self.assertRaises(RuntimeError):
            sso._tenant_domain("evil.example")

    def test_control_root_url_uses_configured_origin_only(self):
        for settings, expected in (
            (
                {"CLINIFY_CONTROL_URL": "https://clinify.salniz.com/nested/path?x=1#fragment"},
                "https://clinify.salniz.com/",
            ),
            (
                {
                    "CLINIFY_CONTROL_URL": "http://clinify.localhost/login",
                    "CLINIFY_SSO_LOCAL_DEVELOPMENT": "true",
                },
                "http://clinify.localhost/",
            ),
        ):
            with self.subTest(settings=settings), patch.object(
                sso, "_setting", side_effect=settings.get
            ):
                self.assertEqual(sso._control_root_url(), expected)

    def test_logout_to_control_terminates_local_session_and_uses_control_root(self):
        database = SimpleNamespace(commit=Mock())
        local = SimpleNamespace(
            login_manager=LoginManager.__new__(LoginManager),
            session=SimpleNamespace(user="admin@example.invalid", sid="tenant-session"),
            request=object(),
            response={},
        )

        with patch.object(sso.frappe, "local", local), patch.object(
            sso.frappe, "session", local.session
        ), patch.object(
            sso.frappe, "request", local.request
        ), patch.object(
            sso.frappe, "db", database
        ), patch("frappe.auth.delete_session") as delete_session, patch.object(
            LoginManager, "run_trigger"
        ), patch.object(
            LoginManager, "clear_cookies"
        ) as clear_cookies, patch.object(
            LoginManager, "login_as_guest"
        ) as login_as_guest, patch.object(
            sso,
            "_control_url",
            return_value="https://clinify.salniz.com/tenant-path",
        ):
            sso.logout_to_control()
        destination = local.response["location"]

        delete_session.assert_called_once_with(
            "tenant-session",
            user="admin@example.invalid",
            reason="User Manually Logged Out",
        )
        clear_cookies.assert_called_once_with()
        login_as_guest.assert_called_once_with()
        database.commit.assert_called_once_with()
        self.assertEqual(
            destination,
            "https://clinify.salniz.com/api/method/"
            "clinify.saas.sso.logout_control_and_redirect",
        )
        self.assertNotIn("al-treat.localhost", destination)

    def test_logout_to_control_rejects_client_redirect_arguments(self):
        with self.assertRaises(TypeError):
            sso.logout_to_control(redirect_to="https://attacker.example/")

    def test_control_logout_terminates_current_session_then_redirects_to_root(self):
        events = []
        database = SimpleNamespace(commit=lambda: events.append("commit"))
        local = SimpleNamespace(
            login_manager=LoginManager.__new__(LoginManager),
            session=SimpleNamespace(user="admin@example.invalid", sid="control-session"),
            request=object(),
            response={},
        )

        with patch.object(sso.frappe, "local", local), patch.object(
            sso.frappe, "session", local.session
        ), patch.object(
            sso.frappe, "request", local.request
        ), patch.object(
            sso.frappe, "db", database
        ), patch("frappe.auth.delete_session") as delete_session, patch.object(
            LoginManager, "run_trigger"
        ), patch.object(
            LoginManager, "clear_cookies"
        ), patch.object(
            LoginManager, "login_as_guest"
        ), patch.object(
            sso, "_is_control_site", return_value=True
        ), patch.object(
            sso, "_control_root_url", return_value="http://clinify.localhost/"
        ):
            sso.logout_control_and_redirect()

        delete_session.assert_called_once_with(
            "control-session",
            user="admin@example.invalid",
            reason="User Manually Logged Out",
        )
        self.assertEqual(events, ["commit"])
        self.assertEqual(local.response["type"], "redirect")
        self.assertEqual(local.response["location"], "http://clinify.localhost/")

    def test_control_logout_endpoint_rejects_tenant_site(self):
        login_manager = SimpleNamespace(logout=Mock())
        fake_frappe = SimpleNamespace(
            PermissionError=PermissionError,
            throw=Mock(side_effect=PermissionError),
            local=SimpleNamespace(login_manager=login_manager),
        )

        with patch.object(sso, "frappe", fake_frappe), patch.object(
            sso, "_is_control_site", return_value=False
        ):
            with self.assertRaises(PermissionError):
                sso.logout_control_and_redirect()

        login_manager.logout.assert_not_called()

    def test_local_development_allows_localhost_http_only(self):
        values = {
            "CLINIFY_CONTROL_URL": "http://clinify.localhost",
            "CLINIFY_SSO_LOCAL_DEVELOPMENT": "true",
        }
        with patch.object(sso, "_setting", side_effect=values.get):
            self.assertEqual(sso._control_url(), "http://clinify.localhost")

        values["CLINIFY_CONTROL_URL"] = "http://evil.example"
        with patch.object(sso, "_setting", side_effect=values.get):
            with self.assertRaises(RuntimeError):
                sso._control_url()

    def test_local_development_tenant_handoff_scheme(self):
        values = {"CLINIFY_SSO_LOCAL_DEVELOPMENT": "true"}
        with patch.object(sso, "_setting", side_effect=values.get):
            self.assertEqual(sso._tenant_handoff_scheme("beta-dental.localhost"), "http")
            self.assertEqual(sso._tenant_handoff_scheme("beta-dental.salniz.com"), "https")

        values["CLINIFY_SSO_LOCAL_DEVELOPMENT"] = "false"
        with patch.object(sso, "_setting", side_effect=values.get):
            self.assertEqual(sso._tenant_handoff_scheme("beta-dental.localhost"), "https")

    def test_redemption_revalidates_tenant_audience_and_destination(self):
        payload = {"tenant": "TENANT-1", "user": "admin@example.test", "site": "clinic1.salniz.com", "domain": "clinic1.salniz.com", "aud": "clinic1.salniz.com|clinic1.salniz.com"}
        fake = SimpleNamespace(db=SimpleNamespace(get_value=lambda *_a, **_k: tenant()))
        with patch.object(sso, "frappe", fake), patch.object(sso, "today", return_value="2026-01-01"), patch.object(sso, "_setting", return_value=None):
            self.assertEqual(sso._tenant_for_handoff(payload).name, "TENANT-1")
            for key, value in (("aud", "other.salniz.com|other.salniz.com"), ("site", "other.salniz.com"), ("domain", "other.salniz.com"), ("user", "other@example.test")):
                bad = dict(payload); bad[key] = value
                with self.assertRaises(RuntimeError): sso._tenant_for_handoff(bad)

    def test_local_identity_rejects_disabled_wrong_role_and_non_system_user(self):
        result = {"user": "admin@example.test", "tenant_code": "CLINIC1"}
        fake = SimpleNamespace(db=SimpleNamespace(get_value=lambda *_a, **_k: None, exists=lambda *_a, **_k: False), get_single=lambda *_: None)
        with patch.object(sso, "frappe", fake):
            with self.assertRaises(RuntimeError): sso._validate_local_identity(result)
        fake.db.get_value = lambda *_a, **_k: SimpleNamespace(enabled=1, user_type="Website User")
        with patch.object(sso, "frappe", fake):
            with self.assertRaises(RuntimeError): sso._validate_local_identity(result)
        fake.db.get_value = lambda *_a, **_k: SimpleNamespace(enabled=1, user_type="System User")
        with patch.object(sso, "frappe", fake):
            with self.assertRaises(RuntimeError): sso._validate_local_identity(result)
        fake.db.get_value = lambda *_a, **_k: SimpleNamespace(enabled=0, user_type="System User")
        with patch.object(sso, "frappe", fake):
            with self.assertRaises(RuntimeError): sso._validate_local_identity(result)

    def test_handoff_generates_csrf_protected_same_origin_post(self):
        fake_frappe = SimpleNamespace(
            request=SimpleNamespace(host="clinic1.salniz.com"),
            local=SimpleNamespace(response={}),
        )

        with patch.object(sso, "frappe", fake_frappe),              patch.object(sso, "get_csrf_token", return_value="TEST-CSRF-TOKEN"),              patch.object(sso, "_tenant_handoff_scheme", return_value="https"),              patch.object(sso, "_handoff_page") as handoff_page:

            sso.handoff()

        handoff_page.assert_called_once_with(
            "https://clinic1.salniz.com/api/method/clinify.saas.sso.consume_handoff",
            "TEST-CSRF-TOKEN",
        )

    def test_handoff_template_uses_fragment_reference_and_csrf_token(self):
        template_path = Path(
            sso.frappe.get_app_path(
                "clinify",
                "www",
                "clinify_sso_handoff.html",
            )
        )

        content = template_path.read_text(encoding="utf-8")

        self.assertIn('method="post"', content)
        self.assertIn('name="reference"', content)
        self.assertIn('name="csrf_token"', content)
        self.assertIn("window.location.hash", content)
        self.assertIn('params.get("reference")', content)
        self.assertIn("window.history.replaceState", content)
        self.assertIn("form.submit()", content)

    def test_one_time_consumption_rejects_replay(self):
        class Lock:
            def __enter__(self): return self
            def __exit__(self, *_): return False
        class Cache:
            def __init__(self): self.values = {sso._handoff_key("x" * 40): "assertion"}
            def make_key(self, key, **_): return key
            def lock(self, *_args, **_): return Lock()
            def get_value(self, key, **_): return self.values.get(key)
            def delete_value(self, key, **_): self.values.pop(key, None)
        cache = Cache()
        with patch.object(sso.frappe, "cache", return_value=cache), patch.object(sso, "_decode", return_value={"nonce": "n"}):
            self.assertEqual(sso._consume_handoff("x" * 40), {"nonce": "n"})
            with self.assertRaises(RuntimeError): sso._consume_handoff("x" * 40)


if __name__ == "__main__":
    unittest.main()
