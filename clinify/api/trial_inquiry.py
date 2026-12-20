import re

import frappe
from frappe import _


DEFAULT_RECIPIENT = "officeasif1@gmail.com"


def _require_system_manager():
    if frappe.session.user == "Guest" or not frappe.has_role("System Manager"):
        frappe.throw(_("Not permitted"), frappe.PermissionError)


def _get_recipient():
    recipient = frappe.db.get_single_value(
        "Clovel Settings",
        "trial_recipient_email"
    )

    if not recipient:
        recipient = DEFAULT_RECIPIENT

        settings = frappe.get_single("Clovel Settings")
        settings.trial_recipient_email = recipient
        settings.save(ignore_permissions=True)
        frappe.db.commit()

    return recipient.strip()


@frappe.whitelist(allow_guest=True, methods=["POST"])
def submit_trial(
    clinic_name=None,
    doctor_name=None,
    mobile=None,
    email=None,
    city=None,
):
    clinic_name = (clinic_name or "").strip()
    doctor_name = (doctor_name or "").strip()
    mobile = (mobile or "").strip()
    email = (email or "").strip()
    city = (city or "").strip()

    if not all([clinic_name, doctor_name, mobile, email, city]):
        frappe.throw(_("All trial enquiry fields are required."))

    if not re.match(
        r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
        email
    ):
        frappe.throw(_("Please enter a valid email address."))

    inquiry = frappe.get_doc({
        "doctype": "Clovel Trial Inquiry",
        "clinic_name": clinic_name,
        "doctor_name": doctor_name,
        "mobile": mobile,
        "email": email,
        "city": city,
        "email_recipient": "",
        "email_status": "Received",
    })

    inquiry.insert(ignore_permissions=True)

    recipient = _get_recipient()

    subject = f'Enquiry: Clovel - "{clinic_name}"'

    inquiry.db_set("email_recipient", recipient)

    message = f"""
<h3>New Clovel Free Trial Enquiry</h3>

<p><strong>Clinic / Practice Name:</strong>
{frappe.utils.escape_html(clinic_name)}</p>

<p><strong>Doctor / Owner Name:</strong>
{frappe.utils.escape_html(doctor_name)}</p>

<p><strong>Mobile Number:</strong>
{frappe.utils.escape_html(mobile)}</p>

<p><strong>Email Address:</strong>
{frappe.utils.escape_html(email)}</p>

<p><strong>City:</strong>
{frappe.utils.escape_html(city)}</p>

<p><strong>Inquiry ID:</strong>
{frappe.utils.escape_html(inquiry.name)}</p>
"""

    try:
        frappe.sendmail(
            recipients=[recipient],
            subject=subject,
            message=message,
            reply_to=email,
            now=False,
        )

        inquiry.db_set("email_status", "Queued")
        inquiry.db_set("email_error", "")

        return {
            "ok": True,
            "inquiry": inquiry.name,
            "email_status": "Queued",
        }

    except Exception as exc:
        error = str(exc)[:1000]

        inquiry.db_set("email_status", "Failed")
        inquiry.db_set("email_error", error)

        frappe.log_error(
            title="Clovel Trial Enquiry Email Failed",
            message=error,
        )

        return {
            "ok": True,
            "inquiry": inquiry.name,
            "email_status": "Failed",
        }


@frappe.whitelist()
def get_settings():
    _require_system_manager()

    return {
        "trial_recipient_email": _get_recipient()
    }


@frappe.whitelist()
def save_settings(trial_recipient_email=None):
    _require_system_manager()

    recipient = (trial_recipient_email or "").strip()

    if not re.match(
        r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
        recipient
    ):
        frappe.throw(_("Please enter a valid recipient email address."))

    settings = frappe.get_single("Clovel Settings")
    settings.trial_recipient_email = recipient
    settings.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "ok": True,
        "trial_recipient_email": recipient
    }
