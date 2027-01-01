# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Daily status job against real rows: documents with, without and with an incomplete validity."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from pulse_gestor import tasks
from pulse_gestor.utils import calculate_status

DOCTYPE = "Gestor Unit Document"


class TestUpdateDocumentStatuses(FrappeTestCase):
	def _document(self, **stored):
		"""Insert a document and then force the stored values, as they are found by the job."""
		type_name = "_Test Job Type"
		if not frappe.db.exists("Gestor Unit Document Type", type_name):
			frappe.get_doc({"doctype": "Gestor Unit Document Type", "tipo": type_name, "ativo": 1}).insert()
		has_expiry = stored.get("possui_validade", 0)
		document = frappe.get_doc(
			{
				"doctype": DOCTYPE,
				"company": frappe.db.get_value("Company", {}, "name"),
				"tipo_documento": type_name,
				"arquivo_pdf": "/private/files/job-test.pdf",
				"possui_validade": has_expiry,
				"data_inicio": add_days(nowdate(), -30) if has_expiry else None,
				"data_fim": add_days(nowdate(), 10) if has_expiry else None,
			}
		).insert()
		frappe.db.set_value(DOCTYPE, document.name, stored, update_modified=False)
		return document.name

	def _stored(self, name):
		return frappe.db.get_value(DOCTYPE, name, ["status", "dias_para_vencimento"])

	def test_job_handles_every_validity_and_is_idempotent(self):
		no_expiry = self._document(possui_validade=0)
		dated = self._document(possui_validade=1, status="Vencido", dias_para_vencimento=99)
		no_end_date = self._document(possui_validade=1, data_fim=None, dias_para_vencimento=5)

		tasks.update_document_statuses()

		self.assertEqual(self._stored(no_expiry), ("Sem validade", 0))
		self.assertEqual(self._stored(dated), ("Válido", 10))
		self.assertEqual(self._stored(no_end_date), ("Válido", 0))
		with patch.object(frappe.db, "set_value") as set_value:
			tasks.update_document_statuses()
		set_value.assert_not_called()

	def test_one_failing_document_does_not_undo_the_others(self):
		bad_end_date = add_days(nowdate(), -5)
		bad = self._document(possui_validade=1, data_fim=bad_end_date, status="Válido")
		good = self._document(possui_validade=1, status="Vencido", dias_para_vencimento=99)

		def fail_on_bad(has_expiry, end_date, today=None):
			if str(end_date) == bad_end_date:
				raise ValueError("bad document")
			return calculate_status(has_expiry, end_date, today)

		with patch.object(tasks, "calculate_status", fail_on_bad):
			tasks.update_document_statuses()

		self.assertEqual(self._stored(good), ("Válido", 10))
		self.assertEqual(self._stored(bad)[0], "Válido")
		self.assertTrue(frappe.db.exists("Error Log", {"reference_doctype": DOCTYPE, "reference_name": bad}))
