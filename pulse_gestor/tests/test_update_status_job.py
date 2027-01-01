# Copyright (c) 2026, Still Pulse and contributors
# For license information, please see license.txt

"""Daily status job against real rows: documents with, without and with an incomplete validity."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from pulse_gestor import tasks

DOCTYPE = "Documentacao da Unidade"


class TestUpdateStatusJob(FrappeTestCase):
	def _document(self, **stored):
		"""Insert a document and then force the stored values, as they are found by the job."""
		type_name = "_Test Job Type"
		if not frappe.db.exists("Tipo de Documento da Unidade", type_name):
			frappe.get_doc(
				{"doctype": "Tipo de Documento da Unidade", "tipo": type_name, "ativo": 1}
			).insert()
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

		# The job commits; keep the test rows inside the transaction that the test case rolls back.
		with patch.object(frappe.db, "commit"):
			tasks.atualizar_status_documentos()

		self.assertEqual(self._stored(no_expiry), ("Sem validade", 0))
		self.assertEqual(self._stored(dated), ("Válido", 10))
		self.assertEqual(self._stored(no_end_date), ("Válido", 0))
		with patch.object(frappe.db, "set_value") as set_value:
			tasks.atualizar_status_documentos()
		set_value.assert_not_called()
