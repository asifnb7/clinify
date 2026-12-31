(() => {
    const fix_workspace_links = () => {
        const link = document.querySelector(
            '.sidebar-item-container[item-name="Reception"] a.item-anchor'
        );

        if (link && link.getAttribute("href") !== "/app/reception-dashboard") {
            link.setAttribute("href", "/app/reception-dashboard");
        }

        const accounting_console_item = document.querySelector(
            '.sidebar-item-container[item-name="Accounting Console Navigation"]'
        );
        const accounting_console_link = accounting_console_item?.querySelector("a.item-anchor");

        if (accounting_console_link) {
            if (accounting_console_link.getAttribute("href") !== "/app/accounting-console") {
                accounting_console_link.setAttribute("href", "/app/accounting-console");
            }
            if (accounting_console_link.getAttribute("title") !== "Accounting Console") {
                accounting_console_link.setAttribute("title", "Accounting Console");
            }
            const label = accounting_console_link.querySelector(".sidebar-item-label");
            if (label && label.textContent.trim() !== "Accounting Console") {
                label.textContent = "Accounting Console";
            }
        }
    };

    fix_workspace_links();

    new MutationObserver(fix_workspace_links).observe(document.body, {
        childList: true,
        subtree: true
    });
})();
