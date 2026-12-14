"""Reconcile the existing Clinify prescription and invoice print formats."""

import frappe

from clinify.patches.install_clinify_invoice_print_format_v1 import (
    INVOICE_LOGO_NEW_MARKER,
    INVOICE_LOGO_OLD_MARKER,
)
from clinify.patches.install_clinify_prescription_print_format_v6 import (
    PRESCRIPTION_AGE_NEW_MARKER,
    PRESCRIPTION_AGE_OLD_MARKER,
)


def _prepare_update(format_name, old_marker, new_marker):
    doc = frappe.get_doc("Print Format", format_name)
    if doc.name != format_name:
        frappe.throw(
            f"Unexpected Print Format returned for '{format_name}'."
        )

    html = doc.html or ""
    old_count = html.count(old_marker)
    new_count = html.count(new_marker)

    if old_count == 0 and new_count == 1:
        return doc, html, False

    if old_count != 1 or new_count != 0:
        frappe.throw(
            f"Unable to safely reconcile Print Format '{format_name}': "
            "expected exactly one old marker or one already-updated marker."
        )

    return doc, html.replace(old_marker, new_marker, 1), True


def execute():
    updates = [
        _prepare_update(
            "Clinify Prescription",
            PRESCRIPTION_AGE_OLD_MARKER,
            PRESCRIPTION_AGE_NEW_MARKER,
        ),
        _prepare_update(
            "Clinify Invoice",
            INVOICE_LOGO_OLD_MARKER,
            INVOICE_LOGO_NEW_MARKER,
        ),
    ]

    for doc, html, changed in updates:
        if changed:
            doc.html = html
            doc.save(ignore_permissions=True)

    return {
        "updated": [
            doc.name
            for doc, _, changed in updates
            if changed
        ],
        "unchanged": [
            doc.name
            for doc, _, changed in updates
            if not changed
        ],
    }
