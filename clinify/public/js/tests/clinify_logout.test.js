const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

function loadLogoutScript() {
    let confirmation;
    let request;
    let destination;
    let errorMessage;
    const application = function Application() {};
    const originalLogout = function originalLogout() {
        return "frappe logout";
    };
    application.prototype.logout = originalLogout;

    const frappe = {
        Application: application,
        confirm(_message, callback) {
            confirmation = callback;
        },
        call(options) {
            request = options;
        },
        msgprint(message) {
            errorMessage = message;
        },
    };
    const window = {
        frappe,
        location: {
            replace(url) {
                destination = url;
            },
        },
        setTimeout(callback) {
            callback();
        },
    };
    const source = fs.readFileSync(
        path.join(__dirname, "..", "clinify_logout.js"),
        "utf8"
    );

    vm.runInNewContext(source, {
        window,
        frappe,
        __: (message) => message,
    });

    return {
        application,
        frappe,
        originalLogout,
        get confirmation() {
            return confirmation;
        },
        get destination() {
            return destination;
        },
        get errorMessage() {
            return errorMessage;
        },
        get request() {
            return request;
        },
    };
}

test("Desk instance logout uses Clinify endpoint and returns to the site root", () => {
    const harness = loadLogoutScript();
    harness.frappe.app = new harness.application();

    assert.notEqual(harness.frappe.Application.prototype.logout, harness.originalLogout);
    assert.equal(harness.frappe.app.logout, harness.frappe.Application.prototype.logout);
    harness.frappe.app.logout();

    assert.equal(typeof harness.confirmation, "function");
    harness.confirmation();
    assert.equal(harness.request.method, "clinify.saas.sso.logout_to_control");
    assert.equal(harness.request.freeze, true);

    harness.request.callback({ message: "https://unexpected.example/" });
    assert.equal(harness.destination, "/");
    assert.equal(harness.frappe.app.logged_out, true);
});

test("logout failures remain on the page and report an error", () => {
    const harness = loadLogoutScript();
    harness.frappe.app = new harness.application();
    harness.frappe.app.logout();
    harness.confirmation();
    harness.request.error();

    assert.equal(harness.destination, undefined);
    assert.equal(harness.frappe.app.logged_out, false);
    assert.equal(harness.errorMessage, "Could not end the session. Please try again.");
});
