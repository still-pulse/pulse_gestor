from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.whatsapp_names import whatsapp_template_doctype


class TestWhatsappTemplateName(FrappeTestCase):
	def test_resolves_the_new_name_then_the_old_one(self):
		for existing, expected in (
			({"Integ WhatsApp Template", "Modelo WhatsApp"}, "Integ WhatsApp Template"),
			({"Modelo WhatsApp"}, "Modelo WhatsApp"),
			(set(), None),
		):
			with patch.object(frappe.db, "exists", lambda dt, name, existing=existing: name in existing):
				self.assertEqual(whatsapp_template_doctype(), expected)
