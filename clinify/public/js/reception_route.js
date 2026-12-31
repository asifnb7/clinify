(() => {
    "use strict";

    const ACCOUNTING_ITEM = "Accounting";
    const ACCOUNTING_CONSOLE_NATIVE = "Accounting Console Navigation";
    const ACCOUNTING_CONSOLE_FALLBACK = "Accounting Console";

    const get_public_sidebar = () =>
        document.querySelector('.standard-sidebar-section[data-title="Public"]') ||
        document.querySelector(".standard-sidebar-section");

    const get_item = (section, name) =>
        section?.querySelector(`.sidebar-item-container[item-name="${name}"]`);

    const create_sidebar_item = ({ name, href, icon }) => {
        const wrapper = document.createElement("div");
        wrapper.className = "sidebar-item-container";
        wrapper.setAttribute("item-parent", "");
        wrapper.setAttribute("item-name", name);
        wrapper.setAttribute("item-public", "1");
        wrapper.setAttribute("item-is-hidden", "0");

        wrapper.innerHTML = `
            <div class="desk-sidebar-item standard-sidebar-item">
                <a
                    href="${href}"
                    class="item-anchor block-click"
                    title="${name}"
                >
                    <span class="sidebar-item-icon" item-icon="${icon}">
                        ${frappe.utils.icon(icon, "md")}
                    </span>
                    <span class="sidebar-item-label">${name}<span>
                </a>
                <div class="sidebar-item-control"></div>
            </div>
            <div class="sidebar-child-item nested-container"></div>
        `;

        return wrapper;
    };

    const place_after = (item, reference) => {
        if (!item || !reference || item === reference) {
            return;
        }

        if (reference.nextElementSibling !== item) {
            reference.parentNode.insertBefore(item, reference.nextElementSibling);
        }
    };

    const place_after_doctor = (item, section) => {
        const doctor = get_item(section, "Doctor");
        const billing = get_item(section, "Billing");

        if (doctor) {
            place_after(item, doctor);
        } else if (billing) {
            section.insertBefore(item, billing);
        } else {
            section.appendChild(item);
        }
    };

    const normalize_accounting = (item) => {
        const link = item?.querySelector("a.item-anchor");
        if (!link) {
            return;
        }

        if (link.getAttribute("href") !== "/app/accounting") {
            link.setAttribute("href", "/app/accounting");
        }

        if (link.getAttribute("title") !== "Accounting") {
            link.setAttribute("title", "Accounting");
        }

        const label = link.querySelector(".sidebar-item-label");
        if (label && label.textContent.trim() !== "Accounting") {
            label.textContent = "Accounting";
        }
    };

    const normalize_accounting_console = (item) => {
        const link = item?.querySelector("a.item-anchor");
        if (!link) {
            return;
        }

        if (link.getAttribute("href") !== "/app/accounting-console") {
            link.setAttribute("href", "/app/accounting-console");
        }

        if (link.getAttribute("title") !== "Accounting Console") {
            link.setAttribute("title", "Accounting Console");
        }

        const label = link.querySelector(".sidebar-item-label");
        if (label && label.textContent.trim() !== "Accounting Console") {
            label.textContent = "Accounting Console";
        }
    };

    const normalize_reception = () => {
        const link = document.querySelector(
            '.sidebar-item-container[item-name="Reception"] a.item-anchor'
        );

        if (link && link.getAttribute("href") !== "/app/reception-dashboard") {
            link.setAttribute("href", "/app/reception-dashboard");
        }
    };

    const ensure_navigation = () => {
        normalize_reception();
        const section = get_public_sidebar();
        if (!section) {
            return;
        }

        let accounting = get_item(section, ACCOUNTING_ITEM);

        if (!accounting) {
            accounting = create_sidebar_item({
                name: ACCOUNTING_ITEM,
                href: "/app/accounting",
                icon: "accounting",
            });
            place_after_doctor(accounting, section);
        }

        normalize_accounting(accounting);

        let accounting_console =
            get_item(section, ACCOUNTING_CONSOLE_NATIVE) ||
            get_item(section, ACCOUNTING_CONSOLE_FALLBACK);

        if (!accounting_console) {
            accounting_console = create_sidebar_item({
                name: ACCOUNTING_CONSOLE_FALLBACK,
                href: "/app/accounting-console",
                icon: "money",
            });
            place_after(accounting_console, accounting);
        }

        normalize_accounting_console(accounting_console);
        place_after(accounting_console, accounting);
    };

    ensure_navigation();

    const observer = new MutationObserver(() => {
        ensure_navigation();
    });

    if (document.body) {
        observer.observe(document.body, {
            childList: true,
            subtree: true,
        });
    }
})();
