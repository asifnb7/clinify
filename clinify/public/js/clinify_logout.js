(function () {
    "use strict";

    function clovelLogout() {
        var app = this;

        if (app.logged_out) {
            return;
        }

        frappe.confirm(
            __("Are you sure you want to log out?"),
            function () {
                app.logged_out = true;

                frappe.call({
                    method: "clinify.saas.sso.logout_to_control",
                    freeze: true,
                    callback: function (response) {
                        if (response && response.exc) {
                            app.logged_out = false;
                            frappe.msgprint(__("Could not end the session. Please try again."));
                            return;
                        }

                        window.location.replace("/");
                    },
                    error: function () {
                        app.logged_out = false;
                        frappe.msgprint(__("Could not end the session. Please try again."));
                    }
                });
            }
        );
    }

    function installClovelLogout() {
        if (!window.frappe || !frappe.Application) {
            return false;
        }

        frappe.Application.prototype.logout = clovelLogout;
        if (frappe.app) {
            frappe.app.logout = clovelLogout;
        }

        return true;
    }

    function waitForFrappeApplication() {
        if (installClovelLogout()) {
            return;
        }

        window.setTimeout(waitForFrappeApplication, 100);
    }

    waitForFrappeApplication();
})();
