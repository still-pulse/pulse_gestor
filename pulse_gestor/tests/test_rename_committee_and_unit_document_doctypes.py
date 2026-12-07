# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 2 (ADR-007): the `Gestor` Comissoes and Documentacao da Unidade DocTypes exist, the old names are gone,
the patch is a no-op on re-run, the Single keeps its values and child rows, and the wave 3 DocTypes (renamed by s06,
ADR-008) link to the new names."""

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.patches import s04_rename_committee_and_unit_document_doctypes as patch

SETTINGS = "Gestor Unit Document Settings"
RECIPIENT = "Gestor Unit Document Expiry Recipient Item"
OLD_SETTINGS = "Configuracoes Documentos da Unidade"


class TestRenameCommitteeAndUnitDocumentDoctypes(FrappeTestCase):
	def test_new_doctypes_exist_and_old_ones_do_not(self):
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			if new == SETTINGS:
				continue
			self.assertTrue(frappe.db.table_exists(new), new)
			self.assertFalse(frappe.db.table_exists(old), old)

	def test_rerun_is_a_no_op(self):
		patch.execute()
		for old, new in patch.RENAMES:
			self.assertTrue(patch._exists_exactly(new), new)
			self.assertFalse(patch._exists_exactly(old), old)
			self.assertFalse(frappe.db.sql("select 1 from `__UserSettings` where `doctype` = %s", old))
			self.assertFalse(frappe.db.sql("select 1 from `tabSingles` where `doctype` = %s", old))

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
		self.assertTrue(patch._exists_exactly("Gestor Committee Type"))
		self.assertFalse(patch._exists_exactly("gestor committee type"))
		self.assertFalse(patch._exists_exactly("Gestor Committée Type"))

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		mapping = dict(patch.RENAMES)
		changed, data = patch._replace_values(
			[
				{"link_to": "Tipo de Comissao", "label": "Tipo de Comissao"},
				{"type": "card", "data": {"card_name": "Documentacao da Unidade"}},
				["Documentacao da Unidade", "status", "=", "Vencido"],
				"Tipo de Comissao interna",
			],
			mapping,
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"link_to": "Gestor Committee Type", "label": "Tipo de Comissao"},
				{"type": "card", "data": {"card_name": "Documentacao da Unidade"}},
				["Gestor Unit Document", "status", "=", "Vencido"],
				"Tipo de Comissao interna",
			],
		)
		self.assertEqual(patch._replace_values({"x": 1}, mapping), (False, {"x": 1}))

	def test_link_and_table_options_point_to_new_names(self):
		expected = {
			("Gestor Committee Type", "categoria_comissao"): "Gestor Committee Category",
			("Gestor Committee Type", "historico_regimento"): "Gestor Committee Bylaw Change Item",
			("Gestor Committee Term", "tipo_comissao"): "Gestor Committee Type",
			("Gestor Unit Document", "tipo_documento"): "Gestor Unit Document Type",
			(SETTINGS, "destinatarios_vencimento"): RECIPIENT,
			# wave 3 DocTypes (renamed by s06, ADR-008) link to the renamed ones
			("Gestor Committee Meeting", "tipo_comissao"): "Gestor Committee Type",
			("Gestor Committee Meeting", "mandato_comissao"): "Gestor Committee Term",
			("Gestor Committee Member", "tipo_comissao"): "Gestor Committee Type",
			("Gestor Committee Member", "mandato_comissao"): "Gestor Committee Term",
		}
		for (doctype, fieldname), options in expected.items():
			self.assertEqual(
				frappe.get_meta(doctype).get_field(fieldname).options, options, (doctype, fieldname)
			)

	def test_settings_is_a_single_and_none_is_submittable(self):
		self.assertTrue(frappe.get_meta(SETTINGS).issingle)
		for _old, new in patch.RENAMES:
			self.assertFalse(frappe.get_meta(new).is_submittable, new)

	def test_child_rows_follow_the_new_parenttype(self):
		company = frappe.get_all("Company", pluck="name", limit=1)
		if not company:
			self.skipTest("no Company on the site")
		category = frappe.get_doc(
			{
				"doctype": "Gestor Committee Category",
				"nome_categoria": f"Teste {frappe.generate_hash(length=8)}",
			}
		).insert()
		parent = frappe.get_doc(
			{
				"doctype": "Gestor Committee Type",
				"nome_tipo": f"Teste rename {frappe.generate_hash(length=8)}",
				"categoria_comissao": category.name,
				"empresa": company[0],
				"regimento": "Texto inicial",
			}
		).insert()
		self.assertEqual(len(parent.historico_regimento), 1)
		child = frappe.qb.DocType("Gestor Committee Bylaw Change Item")
		frappe.qb.update(child).set(child.parenttype, "Tipo de Comissao").where(
			child.parent == parent.name
		).run()
		patch._move_child_parenttype("Tipo de Comissao", "Gestor Committee Type")
		rows = frappe.get_all(
			"Gestor Committee Bylaw Change Item", filters={"parent": parent.name}, pluck="parenttype"
		)
		self.assertEqual(rows, ["Gestor Committee Type"])
		parent.reload()
		self.assertEqual(len(parent.historico_regimento), 1)

	def test_single_values_child_rows_and_references_follow_the_new_name(self):
		company = frappe.get_all("Company", pluck="name", limit=1)
		if not company:
			self.skipTest("no Company on the site")
		frappe.db.set_single_value(SETTINGS, "dias_alerta_vencimento", 17)
		frappe.db.delete(RECIPIENT, {"parent": SETTINGS})
		frappe.get_doc(
			{
				"doctype": RECIPIENT,
				"parent": OLD_SETTINGS,
				"parenttype": OLD_SETTINGS,
				"parentfield": "destinatarios_vencimento",
				"company": company[0],
				"emails": "a@example.com",
				"idx": 1,
			}
		).db_insert()
		singles = frappe.qb.DocType("Singles")
		frappe.qb.update(singles).set(singles.doctype, OLD_SETTINGS).where(singles.doctype == SETTINGS).run()
		version = frappe.get_doc(
			{"doctype": "Version", "ref_doctype": SETTINGS, "docname": OLD_SETTINGS, "data": "{}"}
		).insert(ignore_permissions=True)

		patch._move_single(OLD_SETTINGS, SETTINGS)
		patch._move_child_parenttype(OLD_SETTINGS, SETTINGS)
		frappe.clear_document_cache(SETTINGS, SETTINGS)

		self.assertFalse(frappe.db.sql("select 1 from `tabSingles` where `doctype` = %s", OLD_SETTINGS))
		self.assertEqual(frappe.db.get_single_value(SETTINGS, "dias_alerta_vencimento"), 17)
		rows = frappe.get_all(RECIPIENT, filters={"parent": SETTINGS}, fields=["parenttype", "company"])
		self.assertEqual([(r.parenttype, r.company) for r in rows], [(SETTINGS, company[0])])
		self.assertEqual(len(frappe.get_single(SETTINGS).destinatarios_vencimento), 1)
		self.assertEqual(frappe.db.get_value("Version", version.name, "docname"), SETTINGS)
