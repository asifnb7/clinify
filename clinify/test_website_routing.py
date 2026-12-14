import unittest
from unittest.mock import Mock, patch

from clinify import hooks
from clinify.www import clinify_root_redirect
from clinify.website import get_website_user_home_page


class TestWebsiteHomeRouting(unittest.TestCase):
    def test_guest_root_uses_login_home_page(self):
        self.assertEqual(get_website_user_home_page("Guest"), "login")

    def test_authenticated_root_uses_desk_home_page(self):
        self.assertEqual(
            get_website_user_home_page("doctor@example.com"),
            "clinify_root_redirect",
        )

    def test_frappe_home_page_hook_is_registered(self):
        self.assertEqual(
            hooks.get_website_user_home_page,
            "clinify.website.get_website_user_home_page",
        )

    def test_authenticated_root_controller_redirects_to_app(self):
        frappe_mock = Mock()
        frappe_mock.session.user = "doctor@example.com"
        frappe_mock.redirect.side_effect = RuntimeError

        with patch.object(clinify_root_redirect, "frappe", frappe_mock):
            with self.assertRaises(RuntimeError):
                clinify_root_redirect.get_context({})

        frappe_mock.redirect.assert_called_once_with("/app")

    def test_guest_root_controller_keeps_login_flow(self):
        frappe_mock = Mock()
        frappe_mock.session.user = "Guest"
        frappe_mock.redirect.side_effect = RuntimeError

        with patch.object(clinify_root_redirect, "frappe", frappe_mock):
            with self.assertRaises(RuntimeError):
                clinify_root_redirect.get_context({})

        frappe_mock.redirect.assert_called_once_with("/login")
