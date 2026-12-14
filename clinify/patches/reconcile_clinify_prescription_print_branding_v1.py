"""Reconcile the prescription format with current print-branding helpers."""

from clinify.patches.install_clinify_prescription_print_format_v6 import execute as install


def execute():
	return install()
