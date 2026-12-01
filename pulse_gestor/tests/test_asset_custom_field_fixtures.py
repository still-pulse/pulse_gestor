# Copyright (c) 2026, Still Pulse and contributors
# For license information, please see license.txt

import json
import unicodedata

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor import hooks

EXPECTED = {
	"Location-custom_empresa": ("Location", "Link", "Company"),
	"Asset-custom_número_de_controle_bhcl": ("Asset", "Data", None),
	"Asset-custom_número_patrimônio_prefeitura": ("Asset", "Data", None),
	"Asset-custom_utilização": ("Asset", "Select", "\nEm uso\nOcioso\nEm manutenção\nInservível"),
	"Asset-custom_estado_de_conservação": (
		"Asset",
		"Select",
		"\nExcelente\nBom\nRegular\nRuim\nPéssimo",
	),
}


def _hook_fixture():
	return next(f for f in hooks.fixtures if f.get("dt") == "Custom Field")


class TestAssetCustomFieldFixtures(FrappeTestCase):
	def test_fixture_filter_lists_the_five_fields(self):
		self.assertEqual(set(_hook_fixture()["filters"][0][2]), set(EXPECTED))

	def test_fixture_file_has_exactly_the_filtered_fields(self):
		path = frappe.get_app_path("pulse_gestor", "fixtures", "custom_field.json")
		with open(path, encoding="utf-8") as fixture_file:
			records = json.load(fixture_file)
		self.assertEqual({d["name"] for d in records}, set(EXPECTED))
		for d in records:
			with self.subTest(field=d["name"]):
				self.assertEqual(d["doctype"], "Custom Field")
				self.assertEqual(d["name"], f"{d['dt']}-{d['fieldname']}")
				# no volatile or personal data in the versioned file
				for key in ("owner", "creation", "modified", "modified_by", "idx", "docstatus"):
					self.assertNotIn(key, d)

	def test_fields_exist_on_the_site_from_the_fixtures(self):
		for name, (doctype, fieldtype, options) in EXPECTED.items():
			with self.subTest(field=name):
				# the name may be NFC or NFD depending on its origin: compare normalized
				existing = {
					unicodedata.normalize("NFC", n): n
					for n in frappe.get_all("Custom Field", filters={"dt": doctype}, pluck="name")
				}
				self.assertIn(unicodedata.normalize("NFC", name), existing)
				field = frappe.get_doc("Custom Field", existing[unicodedata.normalize("NFC", name)])
				self.assertEqual(field.fieldtype, fieldtype)
				self.assertEqual(field.options or None, options)
