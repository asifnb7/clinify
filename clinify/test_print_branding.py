import hashlib
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from jinja2 import Environment

from clinify import clinic
from clinify.patches import install_clinify_invoice_print_format_v1 as invoice_patch
from clinify.patches import install_clinify_prescription_print_format_v6 as prescription_patch
from clinify.patches import reconcile_clinify_prescription_print_branding_v1 as prescription_reconcile
from clinify.patches import reconcile_clinify_print_formats_v1 as print_formats_reconcile


class AttributeDict(dict):
	def __getattr__(self, key):
		return self[key]

	def __setattr__(self, key, value):
		self[key] = value


class ClinicDocument:
	def __init__(self, clinic_name, clinic_logo="/files/clinic-logo.png"):
		self.clinic_name = clinic_name
		self.clinic_logo = clinic_logo

	def as_dict(self):
		return {
			"doctype": "Clinic Configuration",
			"clinic_name": self.clinic_name,
			"clinic_logo": self.clinic_logo,
			"brand_primary_color": "#173B82",
		}

	def get(self, fieldname):
		return self.as_dict().get(fieldname)


class TestInvoicePrintFormat(unittest.TestCase):
	def test_patch_creates_the_named_format_without_touching_others(self):
		doc = SimpleNamespace(save=Mock())
		frappe_mock = SimpleNamespace(
			db=SimpleNamespace(exists=Mock(return_value=False), commit=Mock()),
			new_doc=Mock(return_value=doc),
			get_doc=Mock(),
		)

		with patch.object(invoice_patch, "frappe", frappe_mock):
			result = invoice_patch.execute()

		frappe_mock.db.exists.assert_called_once_with("Print Format", "Clinify Invoice")
		frappe_mock.new_doc.assert_called_once_with("Print Format")
		frappe_mock.get_doc.assert_not_called()
		self.assertEqual(doc.name, "Clinify Invoice")
		self.assertEqual(doc.doc_type, "Sales Invoice")
		self.assertEqual(doc.module, "Clinify")
		self.assertEqual(doc.html, invoice_patch.PRINT_HTML)
		doc.save.assert_called_once_with(ignore_permissions=True)
		frappe_mock.db.commit.assert_called_once_with()
		self.assertEqual(result["name"], "Clinify Invoice")

	def test_patch_reconciles_an_existing_format_in_place(self):
		doc = SimpleNamespace(name="Clinify Invoice", save=Mock())
		frappe_mock = SimpleNamespace(
			db=SimpleNamespace(exists=Mock(return_value=True), commit=Mock()),
			new_doc=Mock(),
			get_doc=Mock(return_value=doc),
		)

		with patch.object(invoice_patch, "frappe", frappe_mock):
			result = invoice_patch.execute()

		frappe_mock.db.exists.assert_called_once_with("Print Format", "Clinify Invoice")
		frappe_mock.get_doc.assert_called_once_with("Print Format", "Clinify Invoice")
		frappe_mock.new_doc.assert_not_called()
		self.assertEqual(doc.name, "Clinify Invoice")
		self.assertEqual(doc.module, "Clinify")
		self.assertEqual(doc.html, invoice_patch.PRINT_HTML)
		doc.save.assert_called_once_with(ignore_permissions=True)
		self.assertEqual(result["name"], "Clinify Invoice")

	def test_invoice_html_uses_supported_jinja_and_keeps_technical_name(self):
		self.assertEqual(invoice_patch.PRINT_FORMAT_NAME, "Clinify Invoice")
		self.assertNotRegex(invoice_patch.PRINT_HTML, re.compile(r"\b__\s*\("))
		self.assertIn("Thank you for choosing", invoice_patch.PRINT_HTML)
		self.assertIn("Clovel", invoice_patch.PRINT_HTML)
		self.assertIn(
			'{% set clinic_logo = print_branding.logo_url %}',
			invoice_patch.PRINT_HTML,
		)

	def test_invoice_and_prescription_patches_are_registered_once(self):
		patch_list = Path(__file__).parent.joinpath("patches.txt").read_text()
		self.assertEqual(
			patch_list.count("clinify.patches.install_clinify_invoice_print_format_v1"),
			1,
		)
		self.assertEqual(
			patch_list.count("clinify.patches.reconcile_clinify_prescription_print_branding_v1"),
			1,
		)
		self.assertEqual(
			patch_list.count("clinify.patches.reconcile_clinify_print_formats_v1"),
			1,
		)
		self.assertGreater(
			patch_list.index("clinify.patches.reconcile_clinify_print_formats_v1"),
			patch_list.index("clinify.patches.install_clinify_invoice_print_format_v1"),
		)

	def test_prescription_reconcile_reuses_the_idempotent_installer(self):
		with patch.object(prescription_reconcile, "install", return_value={"name": "Clinify Prescription"}) as install:
			result = prescription_reconcile.execute()

		install.assert_called_once_with()
		self.assertEqual(result["name"], "Clinify Prescription")

	def test_print_format_reconciliation_updates_only_expected_formats_and_is_idempotent(self):
		prescription = SimpleNamespace(
			name="Clinify Prescription",
			html=(
				"<span>{{ doc.patient_age or \"-\" }}</span>"
			),
			save=Mock(),
		)
		invoice = SimpleNamespace(
			name="Clinify Invoice",
			html=(
				"{% set clinic = print_branding.clinic %}\n"
				"    {% set clinic_brand_color = print_branding.brand_primary_color %}"
			),
			save=Mock(),
		)
		frappe_mock = SimpleNamespace(
			get_doc=Mock(side_effect=[prescription, invoice]),
			throw=Mock(side_effect=RuntimeError),
		)

		with patch.object(print_formats_reconcile, "frappe", frappe_mock):
			result = print_formats_reconcile.execute()

		self.assertEqual(
			frappe_mock.get_doc.call_args_list,
			[
				unittest.mock.call("Print Format", "Clinify Prescription"),
				unittest.mock.call("Print Format", "Clinify Invoice"),
			],
		)
		self.assertIn(
			prescription_patch.PRESCRIPTION_AGE_NEW_MARKER,
			prescription.html,
		)
		self.assertIn(invoice_patch.INVOICE_LOGO_NEW_MARKER, invoice.html)
		prescription.save.assert_called_once_with(ignore_permissions=True)
		invoice.save.assert_called_once_with(ignore_permissions=True)
		self.assertEqual(
			result["updated"],
			["Clinify Prescription", "Clinify Invoice"],
		)

		frappe_mock.get_doc.side_effect = None
		frappe_mock.get_doc.side_effect = [prescription, invoice]
		with patch.object(print_formats_reconcile, "frappe", frappe_mock):
			result = print_formats_reconcile.execute()

		prescription.save.assert_called_once_with(ignore_permissions=True)
		invoice.save.assert_called_once_with(ignore_permissions=True)
		self.assertEqual(result["updated"], [])
		self.assertEqual(
			result["unchanged"],
			["Clinify Prescription", "Clinify Invoice"],
		)

	def test_print_format_reconciliation_fails_before_saving_unexpected_html(self):
		prescription = SimpleNamespace(
			name="Clinify Prescription",
			html="<div>unexpected content</div>",
			save=Mock(),
		)
		invoice = SimpleNamespace(
			name="Clinify Invoice",
			html=invoice_patch.INVOICE_LOGO_OLD_MARKER,
			save=Mock(),
		)
		frappe_mock = SimpleNamespace(
			get_doc=Mock(side_effect=[prescription, invoice]),
			throw=Mock(side_effect=RuntimeError),
		)

		with patch.object(print_formats_reconcile, "frappe", frappe_mock):
			with self.assertRaises(RuntimeError):
				print_formats_reconcile.execute()

		prescription.save.assert_not_called()
		invoice.save.assert_not_called()
		frappe_mock.throw.assert_called_once()


class TestPrescriptionPrintBranding(unittest.TestCase):
	def _frappe_mock(self):
		return SimpleNamespace(
			local=SimpleNamespace(),
			_dict=AttributeDict,
			db=SimpleNamespace(exists=Mock(return_value=True)),
			conf=SimpleNamespace(get=Mock(return_value=None)),
			get_all=Mock(),
		)

	def _get_branding(self, clinic_document, frappe_mock):
		with patch.object(clinic, "frappe", frappe_mock), patch.object(
			clinic, "get_current_clinic", return_value=clinic_document
		):
			return clinic.get_print_branding()

	def test_legacy_platform_placeholder_is_printed_as_clovel_without_mutation(self):
		clinic_document = ClinicDocument("Clinify Production")
		frappe_mock = self._frappe_mock()

		with patch.object(clinic, "frappe", frappe_mock), patch.object(
			clinic, "get_current_clinic", return_value=clinic_document
		):
			branding = clinic.get_print_branding()
			cached_branding = clinic.get_print_branding()

		self.assertEqual(branding["clinic"].clinic_name, "Clovel")
		self.assertEqual(clinic_document.clinic_name, "Clinify Production")
		self.assertIs(cached_branding, branding)
		frappe_mock.db.exists.assert_called_once()

	def test_real_clinic_names_are_preserved(self):
		clinic_document = ClinicDocument("Clinify Medical Centre")
		frappe_mock = self._frappe_mock()

		branding = self._get_branding(clinic_document, frappe_mock)

		self.assertEqual(branding["clinic"].clinic_name, "Clinify Medical Centre")
		self.assertEqual(clinic_document.clinic_name, "Clinify Medical Centre")
		self.assertEqual(branding["clinic"].doctype, "Clinic Configuration")

	def test_configured_clinic_logo_is_preferred(self):
		clinic_document = ClinicDocument(
			"Clinify Medical Centre",
			clinic_logo="/files/clinic-logo.png",
		)
		frappe_mock = self._frappe_mock()

		branding = self._get_branding(clinic_document, frappe_mock)

		self.assertEqual(branding["logo_url"], "/files/clinic-logo.png")
		frappe_mock.db.exists.assert_called_once_with(
			"File",
			{
				"file_url": "/files/clinic-logo.png",
				"attached_to_doctype": "Clinic Configuration",
				"attached_to_name": "Clinic Configuration",
			},
		)

	def test_empty_clinic_logo_uses_packaged_logo(self):
		clinic_document = ClinicDocument(
			"Clinify Medical Centre",
			clinic_logo="",
		)
		frappe_mock = self._frappe_mock()

		branding = self._get_branding(clinic_document, frappe_mock)

		self.assertEqual(
			branding["logo_url"],
			"/assets/clinify/images/clinify-logo.png",
		)
		frappe_mock.db.exists.assert_not_called()

	def test_invalid_clinic_logo_uses_packaged_logo(self):
		clinic_document = ClinicDocument(
			"Clinify Medical Centre",
			clinic_logo="/files/missing-logo.png",
		)
		frappe_mock = self._frappe_mock()
		frappe_mock.db.exists.return_value = False

		branding = self._get_branding(clinic_document, frappe_mock)

		self.assertEqual(
			branding["logo_url"],
			"/assets/clinify/images/clinify-logo.png",
		)

	def test_dental_service_names_are_loaded_in_one_deduplicated_query(self):
		frappe_mock = self._frappe_mock()
		frappe_mock.get_all.return_value = [
			AttributeDict(name="DENTAL-001", service_name="Cleaning"),
			AttributeDict(name="DENTAL-002", service_name="Filling"),
		]
		rows = [
			AttributeDict(dental_service="DENTAL-001"),
			AttributeDict(dental_service="DENTAL-002"),
			AttributeDict(dental_service="DENTAL-001"),
		]

		with patch.object(clinic, "frappe", frappe_mock):
			result = clinic.get_dental_service_names(rows)

		frappe_mock.get_all.assert_called_once_with(
			"Dental Service",
			filters={"name": ["in", ["DENTAL-001", "DENTAL-002"]]},
			fields=["name", "service_name"],
			limit_page_length=2,
		)
		self.assertEqual(
			result,
			{"DENTAL-001": "Cleaning", "DENTAL-002": "Filling"},
		)

	def test_empty_dental_service_rows_do_not_query_the_database(self):
		frappe_mock = self._frappe_mock()

		with patch.object(clinic, "frappe", frappe_mock):
			self.assertEqual(clinic.get_dental_service_names([]), {})

		frappe_mock.get_all.assert_not_called()

	def test_prescription_format_and_configuration_identifiers_remain_technical(self):
		self.assertEqual(prescription_patch.PRINT_FORMAT_NAME, "Clinify Prescription")
		self.assertEqual(
			hashlib.sha256(
				prescription_patch.PRINT_HTML.encode("utf-8")
			).hexdigest(),
			prescription_patch.EXPECTED_SHA256,
		)
		self.assertIn("get_print_branding()", prescription_patch.PRINT_HTML)
		self.assertIn(
			'{{ patient_age_parts[0] ~ " Years" if patient_age_parts else "-" }}',
			prescription_patch.PRINT_HTML,
		)
		self.assertNotIn(
			'{{ doc.patient_age or "-" }}',
			prescription_patch.PRINT_HTML,
		)
		age_start = prescription_patch.PRINT_HTML.index(
			"{% set patient_age_parts"
		)
		age_end = prescription_patch.PRINT_HTML.index(
			"}}",
			age_start,
		) + 2
		age_template = Environment().from_string(
			prescription_patch.PRINT_HTML[age_start:age_end]
		)
		self.assertEqual(
			age_template.render(
				doc=SimpleNamespace(
					patient_age="29 Years(s) 4 Month(s) 19 Day(s)"
				)
			),
			"29 Years",
		)
		self.assertEqual(
			age_template.render(doc=SimpleNamespace(patient_age=None)),
			"-",
		)
		self.assertEqual(
			age_template.render(doc=SimpleNamespace(patient_age="")),
			"-",
		)
		self.assertIn(
			'frappe.get_single("Clinic Configuration")',
			Path(clinic.__file__).read_text(),
		)
		self.assertNotIn("Clinify Production", prescription_patch.PRINT_HTML)
