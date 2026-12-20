(function () {
    "use strict";

    var LOGOUT_PATH = "/api/method/clinify.saas.sso.logout_to_control";
    var navigating = false;

    function clovelLogout() {
        if (navigating) {
            return;
        }

        frappe.confirm(
            __("Are you sure you want to log out?"),
            function () {
                navigating = true;
                window.location.assign(LOGOUT_PATH);
            }
        );
    }

    function install() {
        if (!window.frappe || !frappe.Application || !frappe.app) {
            return false;
        }

        // Patch both the prototype and the live application instance.
        // The live instance can otherwise shadow the prototype method.
        frappe.Application.prototype.logout = clovelLogout;
        frappe.app.logout = clovelLogout;

        return true;
    }

    (function wait() {
        if (!install()) {
            window.setTimeout(wait, 100);
        }
    })();
})();
