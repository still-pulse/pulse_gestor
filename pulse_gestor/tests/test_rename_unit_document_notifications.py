"""Verify Notification renames, recipient links, retries, and collisions."""

from unittest.mock import patch as mock_patch

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.patches import s07_rename_unit_document_notifications as patch


class TestRenameUnitDocumentNotifications(FrappeTestCase):
	def _notification(self, name):
		doc = frappe.get_doc(
			{
				"doctype": "Notification",
				"name": name,
				"subject": "Test subject",
				"document_type": "User",
				"event": "New",
				"channel": "System Notification",
			}
		)
		doc.db_insert()
		return doc

	def test_rename_preserves_recipient_and_is_idempotent(self):
		old, new = "Test Notification Old 71", "Test Notification New 71"
		self._notification(old)
		child = frappe.get_doc(
			{
				"doctype": "Notification Recipient",
				"parent": old,
				"parenttype": "Notification",
				"parentfield": "recipients",
				"receiver_by_role": "System Manager",
				"idx": 1,
			}
		)
		child.db_insert()
		with mock_patch.object(patch, "RENAMES", ((old, new),)):
			patch.execute()
			patch.execute()
		self.assertFalse(patch._exists_exactly(old))
		self.assertTrue(patch._exists_exactly(new))
		self.assertEqual(frappe.db.get_value("Notification Recipient", child.name, "parent"), new)
		self.assertEqual(frappe.db.get_value("Notification", new, "subject"), "Test subject")

	def test_collision_stops_before_any_rename(self):
		pairs = (
			("Test Notification A Old 71", "Test Notification A New 71"),
			("Test Notification B Old 71", "Test Notification B New 71"),
		)
		for name in (pairs[0][0], pairs[1][0], pairs[1][1]):
			self._notification(name)
		with mock_patch.object(patch, "RENAMES", pairs), self.assertRaises(frappe.ValidationError):
			patch.execute()
		self.assertTrue(patch._exists_exactly(pairs[0][0]))
		self.assertFalse(patch._exists_exactly(pairs[0][1]))
		self.assertTrue(patch._exists_exactly(pairs[1][0]))
		self.assertTrue(patch._exists_exactly(pairs[1][1]))
