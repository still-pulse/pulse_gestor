# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 1 (ADR-006): the `Gestor` Indicadores DocTypes exist, the old names are gone, the patch is a no-op on
re-run and the deprecated module paths keep the whitelisted endpoints."""

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.patches import s02_rename_indicator_doctypes as patch


class TestRenameIndicatorDoctypes(FrappeTestCase):
	def test_new_doctypes_exist_and_old_ones_do_not(self):
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertTrue(frappe.db.table_exists(new), new)
			self.assertFalse(frappe.db.table_exists(old), old)

	def test_rerun_is_a_no_op(self):
		patch.execute()
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertFalse(frappe.db.sql("select 1 from `__UserSettings` where `doctype` = %s", old))

	def test_both_names_present_stops_the_patch(self):
		old, new = patch.RENAMES[0]
		original = patch._exists_exactly
		patch._exists_exactly = lambda name: True
		try:
			with self.assertRaises(frappe.ValidationError):
				patch._rename_doctype(old, new)
		finally:
			patch._exists_exactly = original

	def test_exact_check_is_accent_and_case_sensitive(self):
		self.assertTrue(patch._exists_exactly("Gestor Triage Protocol"))
		self.assertFalse(patch._exists_exactly("gestor triage protocol"))
		self.assertFalse(patch._exists_exactly("Gestor Triage Prótocol"))

	def test_json_values_are_replaced_only_on_exact_match(self):
		mapping = dict(patch.RENAMES)
		changed, data = patch._replace_values(
			[
				{"link_to": "Especialidade", "label": "Especialidade de atendimento"},
				["Protocolo Nivel", "cor"],
			],
			mapping,
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"link_to": "Gestor Medical Specialty", "label": "Especialidade de atendimento"},
				["Gestor Triage Protocol Level Item", "cor"],
			],
		)
		self.assertEqual(patch._replace_values({"x": 1}, mapping), (False, {"x": 1}))

	def test_link_and_table_options_point_to_new_names(self):
		expected = {
			("Gestor Daily Medical Attendance", "vigencia"): "Gestor Unit Specialty Period",
			(
				"Gestor Daily Medical Attendance",
				"especialidades",
			): "Gestor Daily Medical Attendance Specialty Item",
			("Gestor Daily Medical Attendance Specialty Item", "especialidade"): "Gestor Medical Specialty",
			("Gestor Daily Risk Classification", "protocolo"): "Gestor Triage Protocol",
			(
				"Gestor Daily Risk Classification",
				"niveis_classificados",
			): "Gestor Daily Risk Classification Level Item",
			("Gestor Triage Protocol", "niveis"): "Gestor Triage Protocol Level Item",
			("Gestor Unit Specialty Period", "especialidades"): "Gestor Unit Specialty Period Item",
			("Gestor Unit Specialty Period Item", "especialidade"): "Gestor Medical Specialty",
			("Gestor Unit Triage Protocol Period", "protocolo"): "Gestor Triage Protocol",
		}
		for (doctype, fieldname), options in expected.items():
			self.assertEqual(
				frappe.get_meta(doctype).get_field(fieldname).options, options, (doctype, fieldname)
			)

	def test_submittable_doctypes_stay_submittable(self):
		for doctype in ("Gestor Daily Medical Attendance", "Gestor Daily Risk Classification"):
			self.assertTrue(frappe.get_meta(doctype).is_submittable, doctype)

	def test_child_rows_follow_the_new_parenttype(self):
		parent = frappe.get_doc(
			{
				"doctype": "Gestor Triage Protocol",
				"nome_protocolo": f"Teste rename {frappe.generate_hash(length=8)}",
				"niveis": [
					{"ordem": 1, "nome_nivel": "Vermelho", "cor": "#CB2929", "tempo_maximo_espera_min": 0}
				],
			}
		).insert()
		child = frappe.qb.DocType("Gestor Triage Protocol Level Item")
		frappe.qb.update(child).set(child.parenttype, "Protocolo de Triagem").where(
			child.parent == parent.name
		).run()
		patch._move_child_parenttype("Protocolo de Triagem", "Gestor Triage Protocol")
		rows = frappe.get_all(
			"Gestor Triage Protocol Level Item", filters={"parent": parent.name}, pluck="parenttype"
		)
		self.assertEqual(rows, ["Gestor Triage Protocol"])
		parent.reload()
		self.assertEqual(len(parent.niveis), 1)

	def test_deprecated_module_paths_reexport_the_endpoints(self):
		from pulse_gestor.indicadores.doctype.atendimento_medico_diario import atendimento_medico_diario
		from pulse_gestor.indicadores.doctype.classificacao_de_risco_diaria import (
			classificacao_de_risco_diaria,
		)
		from pulse_gestor.indicadores.doctype.gestor_daily_medical_attendance import (
			gestor_daily_medical_attendance,
		)
		from pulse_gestor.indicadores.doctype.gestor_daily_risk_classification import (
			gestor_daily_risk_classification,
		)

		self.assertIs(
			atendimento_medico_diario.fetch_validity_and_specialties,
			gestor_daily_medical_attendance.fetch_validity_and_specialties,
		)
		self.assertIs(
			classificacao_de_risco_diaria.fetch_protocol_and_levels,
			gestor_daily_risk_classification.fetch_protocol_and_levels,
		)
		self.assertIn(atendimento_medico_diario.fetch_validity_and_specialties, frappe.whitelisted)
		self.assertIn(classificacao_de_risco_diaria.fetch_protocol_and_levels, frappe.whitelisted)
