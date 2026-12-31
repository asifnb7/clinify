import frappe
from frappe.utils import getdate


@frappe.whitelist()
def get_accounting_console_data(filters=None):
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    filters = filters or {}

    date_filters = [["docstatus", "=", 1]]
    if filters.get("from_date"):
        date_filters.append(
            ["posting_date", ">=", getdate(filters["from_date"])]
        )
    if filters.get("to_date"):
        date_filters.append(
            ["posting_date", "<=", getdate(filters["to_date"])]
        )

    sales_invoices = frappe.get_list(
        "Sales Invoice",
        filters=date_filters,
        fields=[
            "name", "posting_date", "customer", "customer_name", "patient",
            "patient_name", "remarks", "grand_total", "outstanding_amount",
            "currency", "cash_bank_account", "is_return",
        ],
        order_by="posting_date desc, creation desc",
        limit_page_length=5000,
    )
    purchase_invoices = frappe.get_list(
        "Purchase Invoice",
        filters=date_filters,
        fields=[
            "name", "posting_date", "supplier", "supplier_name", "remarks",
            "grand_total", "outstanding_amount", "currency", "mode_of_payment",
            "cash_bank_account", "is_return",
        ],
        order_by="posting_date desc, creation desc",
        limit_page_length=5000,
    )

    transactions = []
    transactions.extend(
        _map_invoices(sales_invoices, "Sales Invoice", "Sales Invoice Item", "Income")
    )
    transactions.extend(
        _map_invoices(purchase_invoices, "Purchase Invoice", "Purchase Invoice Item", "Expense")
    )
    transactions.sort(key=lambda row: (row["date"], row["name"]), reverse=True)

    _attach_payment_accounts(transactions)
    for row in transactions:
        row["account"] = ", ".join(
            dict.fromkeys(
                filter(None, (row["account"], row.pop("payment_account", "")))
            )
        )

    return {
        "transactions": transactions,
        "currency": frappe.defaults.get_global_default("currency"),
    }


def _map_invoices(invoices, doctype, child_doctype, transaction_type):
    names = [invoice.name for invoice in invoices]
    if not names:
        return []

    item_rows = frappe.get_all(
        child_doctype,
        filters={"parent": ["in", names], "parenttype": doctype},
        fields=["parent", "item_code", "item_name", "item_group", "amount"],
        limit_page_length=10000,
    )

    items_by_invoice = {}
    for item in item_rows:
        items_by_invoice.setdefault(item.parent, []).append(item)

    result = []
    for invoice in invoices:
        is_return = bool(invoice.is_return)
        amount = float(invoice.grand_total or 0)
        if is_return:
            amount = -abs(amount)

        category_breakdown = []
        categories = set()
        subcategories = set()
        for item in items_by_invoice.get(invoice.name, []):
            category = item.item_group or "Uncategorized"
            subcategory = item.item_name or item.item_code or "General"
            item_amount = float(item.amount or 0)
            if is_return:
                item_amount = -abs(item_amount)
            categories.add(category)
            subcategories.add(subcategory)
            category_breakdown.append({"category": category, "amount": item_amount})

        if not category_breakdown:
            categories.add("Uncategorized")
            subcategories.add("General")
            category_breakdown.append({"category": "Uncategorized", "amount": amount})

        if transaction_type == "Income":
            reference = invoice.patient_name or invoice.customer_name or invoice.patient or invoice.customer
            account = invoice.cash_bank_account or ""
        else:
            reference = invoice.supplier_name or invoice.supplier
            account = invoice.mode_of_payment or invoice.cash_bank_account or ""

        result.append({
            "doctype": doctype,
            "name": invoice.name,
            "date": str(invoice.posting_date),
            "description": invoice.remarks or reference or invoice.name,
            "type": transaction_type,
            "category": ", ".join(sorted(categories)),
            "categories": sorted(categories),
            "subcategory": ", ".join(sorted(subcategories)),
            "subcategories": sorted(subcategories),
            "category_breakdown": category_breakdown,
            "reference": reference or "",
            "account": account,
            "payment_account": "",
            "amount": amount,
            "outstanding": max(float(invoice.outstanding_amount or 0), 0),
            "currency": invoice.currency,
        })
    return result


def _attach_payment_accounts(transactions):
    transaction_names = [row["name"] for row in transactions]
    if not transaction_names:
        return

    references = frappe.get_all(
        "Payment Entry Reference",
        filters={
            "reference_doctype": ["in", ["Sales Invoice", "Purchase Invoice"]],
            "reference_name": ["in", transaction_names],
        },
        fields=["parent", "reference_doctype", "reference_name"],
        limit_page_length=10000,
    )
    payment_names = list({reference.parent for reference in references})
    payments = {}
    if payment_names:
        payments = {
            payment.name: payment
            for payment in frappe.get_list(
                "Payment Entry",
                filters={"name": ["in", payment_names], "docstatus": 1},
                fields=["name", "mode_of_payment", "paid_from", "paid_to", "payment_type"],
                limit_page_length=10000,
            )
        }

    transaction_by_name = {row["name"]: row for row in transactions}
    for reference in references:
        payment = payments.get(reference.parent)
        row = transaction_by_name.get(reference.reference_name)
        if not payment or not row:
            continue
        account = payment.paid_to if row["type"] == "Income" else payment.paid_from
        label = " / ".join(value for value in (payment.mode_of_payment, account) if value)
        if label:
            row["payment_account"] = ", ".join(
                filter(None, (row["payment_account"], label))
            )
