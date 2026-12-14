import frappe


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.redirect("/login")
    frappe.redirect("/app")
