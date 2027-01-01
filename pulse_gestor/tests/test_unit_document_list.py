# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""List view column of days to expiry, run in Node with the value the Frappe list gives a formatter."""

import json
import subprocess
import unittest
from pathlib import Path

LIST_SCRIPT = (
	Path(__file__).parents[1]
	/ "documentacao_da_unidade/doctype/gestor_unit_document/gestor_unit_document_list.js"
)

# Frappe's list_view.js calls a formatter with `doc[fieldname] || ""`, so a stored 0 arrives as "".
RUNNER = """
global.frappe = { listview_settings: {} };
require(process.argv[1]);
const format = frappe.listview_settings["Gestor Unit Document"].formatters.dias_para_vencimento;
const docs = JSON.parse(process.argv[2]);
const column = (doc) => String(format(doc.dias_para_vencimento || "", {}, doc));
console.log(JSON.stringify(docs.map(column)));
"""


def column_texts(*docs):
	output = subprocess.run(
		["node", "-e", RUNNER, str(LIST_SCRIPT), json.dumps(docs)],
		capture_output=True,
		check=True,
		text=True,
	).stdout
	return json.loads(output)


class TestUnitDocumentList(unittest.TestCase):
	def test_days_to_expiry_column(self):
		expiring = {"possui_validade": 1, "data_fim": "2030-01-01"}
		self.assertEqual(
			column_texts(
				{**expiring, "dias_para_vencimento": 0},
				{**expiring, "dias_para_vencimento": 12},
				{**expiring, "dias_para_vencimento": -3},
				{"possui_validade": 0, "data_fim": None, "dias_para_vencimento": 0},
				{"possui_validade": 1, "data_fim": None, "dias_para_vencimento": 0},
			),
			["0", "12", "-3", "", ""],
		)
