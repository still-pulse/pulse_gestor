# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""The Unit Documentation Number Cards are standard module cards, not fixtures.

A fixture is deleted and re-inserted on every migrate, which drops any user edit; a standard card is only re-imported
when its JSON `modified` is newer than the record.
"""

import json

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor import hooks

MODULE = "Documentacao da Unidade"
NUMBER_CARDS = ("Gestor Total Documents", "Gestor Valid Documents", "Gestor Expired Documents")


def _card_path(name):
	folder = frappe.scrub(name)
	return frappe.get_module_path(MODULE, "number_card", folder, f"{folder}.json")


class TestUnitDocumentNumberCards(FrappeTestCase):
	def test_number_card_is_not_a_fixture(self):
		self.assertFalse([f for f in hooks.fixtures if f.get("dt") == "Number Card"])

	def test_standard_json_of_each_card(self):
		for name in NUMBER_CARDS:
			with self.subTest(card=name), open(_card_path(name), encoding="utf-8") as card_file:
				card = json.load(card_file)
				self.assertEqual(card["name"], name)
				self.assertEqual(card["doctype"], "Number Card")
				self.assertEqual(card["is_standard"], 1)
				self.assertEqual(card["module"], MODULE)
				self.assertEqual(card["document_type"], "Gestor Unit Document")

	def test_cards_are_standard_on_the_site(self):
		for name in NUMBER_CARDS:
			with self.subTest(card=name):
				self.assertEqual(
					frappe.db.get_value("Number Card", name, ["is_standard", "module"]), (1, MODULE)
				)
