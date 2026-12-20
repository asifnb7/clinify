(function () {
    "use strict";

    /*
     * CLOVEL SIDEBAR HIDE
     *
     * The Clovel workspace navigation item is not required.
     * Hide only the exact "Clovel" item inside the Frappe
     * sidebar.
     *
     * Do not hide Clovel text elsewhere, such as breadcrumbs.
     * Do not alter routing, Workspace records, SSO, login,
     * logout, or application data.
     */

    function hide_clovel_sidebar_item() {
        var sidebar =
            document.querySelector(".layout-side-section") ||
            document.querySelector(".desk-sidebar") ||
            document.querySelector(".standard-sidebar");

        if (!sidebar) {
            return;
        }

        var elements = sidebar.querySelectorAll("*");

        elements.forEach(function (element) {
            if (element.children.length !== 0) {
                return;
            }

            if ((element.textContent || "").trim() !== "Clovel") {
                return;
            }

            var item =
                element.closest(".standard-sidebar-item") ||
                element.closest(".sidebar-item") ||
                element.closest(".desk-sidebar-item") ||
                element.closest("a") ||
                element.parentElement;

            if (!item) {
                return;
            }

            item.style.display = "none";
            item.setAttribute("data-clovel-hidden", "1");
        });
    }

    function install() {
        hide_clovel_sidebar_item();

        if (!document.body) {
            return;
        }

        var observer = new MutationObserver(function () {
            hide_clovel_sidebar_item();
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", install);
    } else {
        install();
    }
})();
