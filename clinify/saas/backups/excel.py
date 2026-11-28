"""Human-readable Clinify tenant backup workbook exporter."""

from __future__ import annotations

from datetime import datetime
from html import unescape
import re
from pathlib import Path
from typing import Any

import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


EXPORT_SHEETS = {
    "Patients": {
        "doctype": "Patient",
        "fields": [
            ("name", "Record ID"),
            ("custom_clinify_patient_id", "Clinify Patient ID"),
            ("patient_name", "Patient Name"),
            ("first_name", "First Name"),
            ("middle_name", "Middle Name"),
            ("last_name", "Last Name"),
            ("sex", "Gender"),
            ("dob", "Date of Birth"),
            ("blood_group", "Blood Group"),
            ("mobile", "Mobile"),
            ("phone", "Phone"),
            ("email", "Email"),
            ("status", "Status"),
            ("abha_address", "ABHA Address"),
            ("abha_number", "ABHA Number"),
            ("uid", "Identification Number"),
            ("occupation", "Occupation"),
            ("marital_status", "Marital Status"),
            ("allergies", "Allergies"),
            ("medication", "Medication"),
            ("medical_history", "Medical History"),
            ("surgical_history", "Surgical History"),
            ("tobacco_past_use", "Tobacco Use - Past"),
            ("tobacco_current_use", "Tobacco Use - Current"),
            ("alcohol_past_use", "Alcohol Use - Past"),
            ("alcohol_current_use", "Alcohol Use - Current"),
            ("surrounding_factors", "Occupational / Environmental Factors"),
            ("other_risk_factors", "Other Risk Factors"),
        ],
    },
    "Doctors": {
        "doctype": "Healthcare Practitioner",
        "fields": [
            ("name", "Record ID"),
            ("practitioner_name", "Doctor Name"),
            ("first_name", "First Name"),
            ("middle_name", "Middle Name"),
            ("last_name", "Last Name"),
            ("gender", "Gender"),
            ("status", "Status"),
            ("mobile_phone", "Mobile"),
            ("residence_phone", "Phone"),
            ("office_phone", "Office Phone"),
            ("practitioner_type", "Practitioner Type"),
            ("qualifications", "Qualifications"),
            ("custom_specialization", "Specialization"),
            ("custom_qualification", "Qualification"),
            ("custom_registration_number", "Registration Number"),
            ("custom_experience_years", "Experience (Years)"),
            ("email_id", "Email"),
            ("user_id", "User"),
        ],
    },
    "Appointments": {
        "doctype": "Patient Appointment",
        "fields": [
            ("name", "Record ID"),
            ("patient", "Patient"),
            ("patient_name", "Patient Name"),
            ("practitioner", "Doctor"),
            ("practitioner_name", "Doctor Name"),
            ("appointment_date", "Appointment Date"),
            ("appointment_time", "Appointment Time"),
            ("appointment_datetime", "Appointment Datetime"),
            ("status", "Status"),
            ("custom_reception_status", "Reception Status"),
            ("appointment_type", "Appointment Type"),
            ("department", "Department"),
            ("service_unit", "Service Unit"),
            ("duration", "Duration (Minutes)"),
            ("mode_of_payment", "Mode of Payment"),
            ("billing_item", "Billing Item"),
            ("invoiced", "Invoiced"),
            ("paid_amount", "Paid Amount"),
            ("ref_sales_invoice", "Sales Invoice"),
            ("position_in_queue", "Queue Position"),
            ("notes", "Notes"),
        ],
    },
    "Encounters": {
        "doctype": "Patient Encounter",
        "fields": [
            ("name", "Record ID"),
            ("patient", "Patient"),
            ("patient_name", "Patient Name"),
            ("practitioner", "Doctor"),
            ("practitioner_name", "Doctor Name"),
            ("encounter_date", "Encounter Date"),
            ("encounter_time", "Encounter Time"),
            ("status", "Status"),
            ("appointment", "Appointment"),
            ("medical_department", "Department"),
            ("encounter_comment", "Chief Complaint"),
            ("custom_doctor_notes", "Doctor Notes"),
            ("custom_tooth_area", "Tooth / Area"),
            ("custom_procedure_type", "Procedure Type"),
            ("custom_dental_notes", "Dental Notes"),
            ("custom_follow_up_required", "Follow Up Required"),
            ("custom_follow_up_after_days", "Follow Up After (Days)"),
            ("custom_follow_up_date", "Follow Up Date"),
            ("invoiced", "Invoiced"),
        ],
    },
    "Prescriptions": {
        "doctype": "Drug Prescription",
        "fields": [
            ("name", "Record ID"),
            ("parent", "Encounter / Parent"),
            ("medication", "Medication"),
            ("drug_code", "Medicine Item"),
            ("drug_name", "Medicine Name"),
            ("strength", "Strength"),
            ("strength_uom", "Strength UOM"),
            ("dosage_form", "Dosage Form"),
            ("dosage", "Dosage"),
            ("interval", "Interval"),
            ("interval_uom", "Interval UOM"),
            ("period", "Period"),
            ("custom_instruction", "Instruction"),
            ("number_of_repeats_allowed", "Repeats Allowed"),
            ("comment", "Comment"),
        ],
    },
    "Medication Requests": {
        "doctype": "Medication Request",
        "fields": [
            ("name", "Record ID"),
            ("patient", "Patient"),
            ("patient_name", "Patient Name"),
            ("practitioner", "Doctor"),
            ("practitioner_name", "Doctor Name"),
            ("medication", "Medication"),
            ("medication_item", "Medicine Item"),
            ("order_date", "Order Date"),
            ("expected_date", "Expected By"),
            ("status", "Status"),
            ("quantity", "Quantity"),
            ("dosage_form", "Dosage Form"),
            ("dosage", "Dosage"),
            ("period", "Period"),
            ("order_description", "Order Description"),
            ("billing_status", "Billing Status"),
        ],
    },
    "Invoices": {
        "doctype": "Sales Invoice",
        "fields": [
            ("name", "Invoice No"),
            ("patient", "Patient"),
            ("patient_name", "Patient Name"),
            ("customer", "Customer"),
            ("customer_name", "Customer Name"),
            ("ref_practitioner", "Referring Doctor"),
            ("custom_primary_doctor", "Primary Doctor"),
            ("posting_date", "Posting Date"),
            ("posting_time", "Posting Time"),
            ("due_date", "Due Date"),
            ("status", "Status"),
            ("currency", "Currency"),
            ("net_total", "Net Total"),
            ("total_taxes_and_charges", "Taxes"),
            ("grand_total", "Grand Total"),
            ("paid_amount", "Paid Amount"),
            ("outstanding_amount", "Outstanding Amount"),
            ("is_return", "Return"),
            ("remarks", "Remarks"),
        ],
    },
    "Invoice Items": {
        "doctype": "Sales Invoice Item",
        "fields": [
            ("parent", "Invoice No"),
            ("item_code", "Item"),
            ("item_name", "Item Name"),
            ("description", "Description"),
            ("qty", "Quantity"),
            ("uom", "UOM"),
            ("rate", "Rate"),
            ("amount", "Amount"),
            ("discount_percentage", "Discount %"),
            ("discount_amount", "Discount Amount"),
            ("practitioner", "Doctor"),
            ("medical_department", "Department"),
            ("service_unit", "Service Unit"),
        ],
    },
    "Payments": {
        "doctype": "Payment Entry",
        "fields": [
            ("name", "Payment No"),
            ("payment_type", "Payment Type"),
            ("posting_date", "Posting Date"),
            ("company", "Company"),
            ("mode_of_payment", "Mode of Payment"),
            ("party_type", "Party Type"),
            ("party", "Party"),
            ("party_name", "Party Name"),
            ("paid_amount", "Paid Amount"),
            ("received_amount", "Received Amount"),
            ("total_allocated_amount", "Allocated Amount"),
            ("unallocated_amount", "Unallocated Amount"),
            ("reference_no", "Reference No"),
            ("reference_date", "Reference Date"),
            ("status", "Status"),
            ("remarks", "Remarks"),
        ],
    },
    "Customers": {
        "doctype": "Customer",
        "fields": [
            ("name", "Customer ID"),
            ("customer_name", "Customer Name"),
            ("customer_type", "Customer Type"),
            ("customer_group", "Customer Group"),
            ("territory", "Territory"),
            ("gender", "Gender"),
            ("mobile_no", "Mobile"),
            ("email_id", "Email"),
            ("website", "Website"),
            ("customer_details", "Customer Details"),
            ("tax_id", "Tax ID"),
            ("disabled", "Disabled"),
        ],
    },
    "Contacts": {
        "doctype": "Contact",
        "fields": [
            ("name", "Contact ID"),
            ("full_name", "Full Name"),
            ("first_name", "First Name"),
            ("middle_name", "Middle Name"),
            ("last_name", "Last Name"),
            ("email_id", "Email"),
            ("phone", "Phone"),
            ("mobile_no", "Mobile"),
            ("company_name", "Company"),
            ("designation", "Designation"),
            ("is_primary_contact", "Primary Contact"),
            ("is_billing_contact", "Billing Contact"),
            ("status", "Status"),
        ],
    },
    "Addresses": {
        "doctype": "Address",
        "fields": [
            ("name", "Address ID"),
            ("address_title", "Address Title"),
            ("address_type", "Address Type"),
            ("address_line1", "Address Line 1"),
            ("address_line2", "Address Line 2"),
            ("city", "City"),
            ("state", "State"),
            ("country", "Country"),
            ("pincode", "Postal Code"),
            ("email_id", "Email"),
            ("phone", "Phone"),
            ("is_primary_address", "Primary Address"),
            ("is_shipping_address", "Shipping Address"),
        ],
    },
}


def _safe_value(value: Any) -> Any:
    """Convert Frappe values into Excel-friendly values."""
    if value is None:
        return ""
    if isinstance(value, (str, int, float, datetime)):
        if isinstance(value, str) and "<" in value and ">" in value:
            value = re.sub(r"<[^>]+>", " ", value)
            value = unescape(value)
            value = re.sub(r"\\s+", " ", value).strip()
        return value
    return str(value)


def _available_fields(doctype: str, fields: list[tuple[str, str]]) -> list[tuple[str, str]]:
    meta = frappe.get_meta(doctype)
    available = {"name"} | {df.fieldname for df in meta.fields}
    return [(fieldname, label) for fieldname, label in fields if fieldname in available]


def export_tenant_excel(output_path: str | Path) -> dict[str, Any]:
    """Export the current tenant's clinic-facing operational data to XLSX."""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    site = frappe.local.site
    tenant_name = frappe.db.get_single_value("Clinic Configuration", "clinic_name")

    workbook = Workbook()
    summary = workbook.active
    summary.title = "Summary"

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="1F4E78",
    )
    header_font = Font(
        color="FFFFFF",
        bold=True,
    )

    summary_rows = [
        ("Backup Type", "Human-readable clinic data export"),
        ("Site", site),
        ("Clinic", tenant_name or site),
        ("Generated At (UTC)", datetime.utcnow()),
        ("", ""),
    ]

    summary.append(["Clinify Clinic Backup", ""])
    summary.append(["Field", "Value"])

    for row in summary_rows:
        summary.append(list(row))

    counts: list[tuple[str, int]] = []

    for sheet_name, config in EXPORT_SHEETS.items():
        doctype = config["doctype"]

        if not frappe.db.exists("DocType", doctype):
            counts.append((sheet_name, 0))
            continue

        fields = _available_fields(doctype, config["fields"])
        fieldnames = [fieldname for fieldname, _ in fields]
        labels = [label for _, label in fields]

        sheet = workbook.create_sheet(sheet_name)
        sheet.append(labels)

        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )

        rows = frappe.get_all(
            doctype,
            fields=fieldnames,
            order_by="creation asc",
            limit_page_length=0,
        )

        for row in rows:
            sheet.append([
                _safe_value(row.get(fieldname))
                for fieldname in fieldnames
            ])

        counts.append((sheet_name, len(rows)))

        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

        for column_cells in sheet.columns:
            max_length = 0
            column_index = column_cells[0].column

            for cell in column_cells[:1000]:
                value = "" if cell.value is None else str(cell.value)
                max_length = max(max_length, len(value))

            sheet.column_dimensions[
                get_column_letter(column_index)
            ].width = min(max(max_length + 2, 12), 45)

    summary.append(["", ""])
    summary.append(["Sheet", "Records"])

    for cell in summary[summary.max_row]:
        cell.fill = header_fill
        cell.font = header_font

    for sheet_name, count in counts:
        summary.append([sheet_name, count])

    summary.freeze_panes = "A3"

    for column in ("A", "B"):
        summary.column_dimensions[column].width = 32

    workbook.save(output_path)

    return {
        "site": site,
        "clinic": tenant_name or site,
        "output_path": str(output_path),
        "sheets": dict(counts),
        "total_records": sum(count for _, count in counts),
    }
