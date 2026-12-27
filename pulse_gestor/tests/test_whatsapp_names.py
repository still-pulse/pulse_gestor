"""The WhatsApp Template DocType resolves to whichever name exists (before or after the integracoes rename)."""

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor import signature_profiles, whatsapp_names
from pulse_gestor.comissoes.doctype.gestor_committee_meeting import gestor_committee_meeting

NEW, OLD = "Integ WhatsApp Template", "Modelo WhatsApp"


def doctypes_exist(*existing, seeded=False):
	"""frappe.db.exists stand-in: the two template names exist only if listed; other checks are real."""
	real = frappe.db.exists

	def exists(doctype, name=None, *args, **kwargs):
		if doctype == "DocType" and name in (NEW, OLD):
			return name if name in existing else None
		if doctype in (NEW, OLD):
			return name if seeded else None
		return real(doctype, name, *args, **kwargs)

	return exists


class TestWhatsAppNames(FrappeTestCase):
	def setUp(self):
		whatsapp_names.clear_cache()
		self.addCleanup(whatsapp_names.clear_cache)

	def resolve(self, *existing):
		whatsapp_names.clear_cache()
		with patch.object(whatsapp_names.frappe.db, "exists", side_effect=doctypes_exist(*existing)):
			return whatsapp_names.whatsapp_template_doctype()

	def test_resolves_new_old_or_none(self):
		self.assertEqual(self.resolve(OLD), OLD)
		self.assertEqual(self.resolve(NEW), NEW)
		self.assertEqual(self.resolve(NEW, OLD), NEW)
		self.assertIsNone(self.resolve())

	def test_result_is_cached_per_request(self):
		with patch.object(whatsapp_names.frappe.db, "exists", return_value=True) as exists:
			whatsapp_names.whatsapp_doctype(NEW, OLD)
			whatsapp_names.whatsapp_doctype(NEW, OLD)
		exists.assert_called_once_with("DocType", NEW)

	def test_cache_is_dropped_by_clear_cache(self):
		self.assertEqual(self.resolve(OLD), OLD)
		with patch.object(whatsapp_names.frappe.db, "exists", side_effect=doctypes_exist(NEW)):
			self.assertEqual(whatsapp_names.whatsapp_template_doctype(), OLD)  # still the cached answer
			whatsapp_names.clear_cache()
			self.assertEqual(whatsapp_names.whatsapp_template_doctype(), NEW)

	def seed(self, *existing, seeded=False):
		inserted = []

		def get_doc(values):
			inserted.append(values)
			return MagicMock()

		with (
			patch.object(frappe.db, "exists", side_effect=doctypes_exist(*existing, seeded=seeded)),
			patch.object(signature_profiles.frappe, "get_doc", side_effect=get_doc),
		):
			signature_profiles.ensure_convocation_template()
		return inserted

	def test_seeding_uses_the_existing_name(self):
		for existing, expected in (((OLD,), OLD), ((NEW,), NEW), ((NEW, OLD), NEW)):
			inserted = self.seed(*existing)
			self.assertEqual([values["doctype"] for values in inserted], [expected], existing)
			self.assertEqual(inserted[0]["titulo"], signature_profiles.CONVOCATION_TEMPLATE)
			self.assertEqual(inserted[0]["documento"], signature_profiles.MEETING)

	def test_seeding_skipped_when_the_template_exists(self):
		for existing in (OLD, NEW):
			self.assertEqual(self.seed(existing, seeded=True), [], existing)

	def test_seeding_skipped_without_integracoes(self):
		self.assertEqual(self.seed(), [])

	def test_convocation_refused_without_either_name(self):
		meeting = MagicMock()
		with (
			patch.object(gestor_committee_meeting.frappe, "get_doc", return_value=meeting),
			patch.object(
				gestor_committee_meeting.frappe,
				"get_installed_apps",
				return_value=["frappe", "integracoes_customizadas"],
			),
			patch.object(frappe.db, "exists", side_effect=doctypes_exist()),
		):
			with self.assertRaises(frappe.ValidationError):
				gestor_committee_meeting.send_convocation("MEETING-TEST")
		meeting.add_comment.assert_not_called()
