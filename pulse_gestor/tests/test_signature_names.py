"""The Signature Template DocType resolves to whichever name exists (before or after the assinatura rename)."""

from unittest.mock import MagicMock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor import signature_names, signature_profiles

NEW, OLD = "Sign Template", "Modelo de Assinatura"


def doctypes_exist(*existing):
	"""frappe.db.exists stand-in: the two template names exist only if listed; other checks are real."""
	real = frappe.db.exists

	def exists(doctype, name=None, *args, **kwargs):
		if doctype == "DocType" and name in (NEW, OLD):
			return name if name in existing else None
		if doctype in (NEW, OLD):
			return None  # no template seeded yet
		return real(doctype, name, *args, **kwargs)

	return exists


class TestSignatureNames(FrappeTestCase):
	def setUp(self):
		signature_names.clear_cache()
		self.addCleanup(signature_names.clear_cache)

	def resolve(self, *existing):
		signature_names.clear_cache()
		with patch.object(signature_names.frappe.db, "exists", side_effect=doctypes_exist(*existing)):
			return signature_names.sign_template_doctype()

	def test_resolves_new_old_or_none(self):
		self.assertEqual(self.resolve(NEW), NEW)
		self.assertEqual(self.resolve(OLD), OLD)
		self.assertEqual(self.resolve(NEW, OLD), NEW)
		self.assertIsNone(self.resolve())

	def test_result_is_cached_per_request(self):
		with patch.object(signature_names.frappe.db, "exists", return_value=True) as exists:
			signature_names.signature_doctype(NEW, OLD)
			signature_names.signature_doctype(NEW, OLD)
		exists.assert_called_once_with("DocType", NEW)

	def test_seeding_uses_the_existing_name(self):
		for existing in (NEW, OLD):
			inserted = []

			def get_doc(values, inserted=inserted):
				inserted.append(values["doctype"])
				return MagicMock()

			with (
				patch.object(frappe.db, "exists", side_effect=doctypes_exist(existing)),
				patch.object(signature_profiles.frappe, "get_doc", side_effect=get_doc),
			):
				signature_profiles.ensure_signature_templates()
			self.assertTrue(inserted, existing)
			self.assertEqual(set(inserted), {existing})

	def test_seeding_skipped_without_assinatura(self):
		with (
			patch.object(frappe.db, "exists", side_effect=doctypes_exist()),
			patch.object(signature_profiles.frappe, "get_doc") as get_doc,
		):
			signature_profiles.ensure_signature_templates()
		get_doc.assert_not_called()
