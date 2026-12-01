# Copyright (c) 2026, Still Pulse and contributors
# For license information, please see license.txt

"""Install/migrate hooks and scheduled jobs do not commit manually (rule frappe-manual-commit).

Frappe already commits the transaction: `install-app` and `SiteMigration` (`@atomic` steps) and `execute_job`
for scheduled jobs.
"""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor import tasks
from pulse_gestor.print_formats import DEFAULT_PRINT_FORMATS, preserve_accented_legacy_print_formats
from pulse_gestor.setup import install


class TestNoManualCommit(FrappeTestCase):
	def test_before_migrate_does_not_commit(self):
		with patch.object(frappe.db, "commit") as commit:
			preserve_accented_legacy_print_formats()
		commit.assert_not_called()

	def test_after_install_does_not_commit_and_sets_default_formats(self):
		with patch.object(frappe.db, "commit") as commit:
			install.after_install()
		commit.assert_not_called()
		self.assertEqual(frappe.get_meta("Asset").default_print_format, DEFAULT_PRINT_FORMATS["Asset"])

	def test_after_migrate_does_not_commit(self):
		with patch.object(frappe.db, "commit") as commit:
			install.after_migrate()
		commit.assert_not_called()

	def test_update_document_statuses_writes_without_commit(self):
		document = frappe._dict(
			name="DOC-TESTE",
			possui_validade=1,
			data_fim="2000-01-01",
			status="Válido",
			dias_para_vencimento=1,
		)
		with (
			patch("pulse_gestor.tasks.frappe.get_all", return_value=[document]),
			patch("pulse_gestor.tasks.frappe.db.set_value") as set_value,
			patch("pulse_gestor.tasks.frappe.db.commit") as commit,
		):
			tasks.update_document_statuses()
		commit.assert_not_called()
		values = set_value.call_args.args[2]
		self.assertEqual(values["status"], "Vencido")
