"""Verify Notification renames, recipient links, retries, and collisions."""

import json
from pathlib import Path
from unittest.mock import MagicMock
from unittest.mock import patch as mock_patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils.fixtures import import_fixtures

from pulse_gestor.patches import s07_rename_unit_document_notifications as patch
from pulse_gestor.setup import install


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

	def _sync_fixtures_without_other_fixture_writes(self):
		# Exercise Frappe's fixture discovery without committing unrelated fixtures from this test.
		with mock_patch("frappe.utils.fixtures.import_doc") as importer:
			import_fixtures("pulse_gestor")
		for call in importer.call_args_list:
			data = json.loads(Path(call.args[0]).read_text(encoding="utf-8"))
			self.assertFalse(any(row.get("doctype") == "Notification" for row in data))

	def test_edited_old_and_existing_new_survive_fixture_sync_and_repeat(self):
		old, new = "Test Edited Old 71", "Test Edited New 71"
		self._notification(old)
		child = frappe.get_doc(
			{
				"doctype": "Notification Recipient",
				"parent": old,
				"parenttype": "Notification",
				"parentfield": "recipients",
				"receiver_by_role": "System Manager",
			}
		)
		child.db_insert()
		with mock_patch.object(patch, "RENAMES", ((old, new),)):
			for _ in range(2):
				patch.execute()
				self._sync_fixtures_without_other_fixture_writes()
				self.assertEqual(frappe.db.get_value("Notification", new, "subject"), "Test subject")
				self.assertEqual(frappe.db.get_value("Notification Recipient", child.name, "parent"), new)
				self.assertEqual(
					frappe.db.get_value("Notification Recipient", child.name, "receiver_by_role"),
					"System Manager",
				)
				self.assertFalse(patch._exists_exactly(old))

	def test_existing_new_name_is_not_overwritten(self):
		old, new = "Test Existing Old 71", "Test Existing New 71"
		self._notification(new)
		with mock_patch.object(patch, "RENAMES", ((old, new),)):
			patch.execute()
			self._sync_fixtures_without_other_fixture_writes()
		self.assertFalse(patch._exists_exactly(old))
		self.assertEqual(frappe.db.get_value("Notification", new, "subject"), "Test subject")

	def test_site_renamed_rule_is_not_duplicated_by_migration(self):
		old, new, custom = "Test Site Old 71", "Test Site New 71", "Test Site Custom 71"
		self._notification(custom)
		with mock_patch.object(patch, "RENAMES", ((old, new),)):
			for _ in range(2):
				patch.execute()
				self._sync_fixtures_without_other_fixture_writes()
				self.assertTrue(patch._exists_exactly(custom))
				self.assertFalse(patch._exists_exactly(old))
				self.assertFalse(patch._exists_exactly(new))

	def test_install_seeds_defaults_once_and_preserves_existing(self):
		values = json.loads(Path(install.__file__).with_name("unit_document_notifications.json").read_text())
		stored = {}

		def exists(doctype, name):
			return name in stored

		def get_doc(data):
			doc = MagicMock()
			doc.insert.side_effect = lambda **kwargs: stored.setdefault(data["name"], data.copy())
			return doc

		with (
			mock_patch.object(frappe.db, "exists", side_effect=exists),
			mock_patch.object(frappe, "get_doc", side_effect=get_doc),
		):
			install.seed_unit_document_notifications()
			self.assertEqual(set(stored), {row["name"] for row in values})
			stored[values[0]["name"]]["subject"] = "Site edit"
			install.seed_unit_document_notifications()
			self.assertEqual(stored[values[0]["name"]]["subject"], "Site edit")
			self.assertEqual(len(stored), 2)

	def test_alert_days_targets_canonical_expiring_notification(self):
		with (
			mock_patch.object(frappe.db, "exists", return_value=True),
			mock_patch.object(frappe.db, "get_single_value", return_value=12),
			mock_patch.object(frappe.db, "get_value", return_value=30),
			mock_patch.object(frappe.db, "set_value") as setter,
		):
			install.sync_alert_days()
		setter.assert_called_once_with(
			"Notification", "Gestor Unit Document Expiring", "days_in_advance", 12, update_modified=False
		)
