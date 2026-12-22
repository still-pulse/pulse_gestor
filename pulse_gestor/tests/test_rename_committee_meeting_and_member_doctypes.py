# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2 wave 3 (ADR-008): the `Gestor` committee meeting and member DocTypes exist, the old names are gone, the
patch is a no-op on re-run, child rows follow the new parenttype, the meeting Sign Template follows the DocType name,
the e-signature hooks resolve under both names, and the old whitelisted paths still work."""

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.patches import s06_rename_committee_meeting_and_member_doctypes as patch
from pulse_gestor.signature_names import sign_template_doctype

MEETING = "Gestor Committee Meeting"
OLD_MEETING = "Reuniao de Comissao"
MEMBER_ITEM = "Gestor Committee Member Item"
OLD_MEMBER_ITEM = "Comissao Membro"


class TestRenameCommitteeMeetingAndMemberDoctypes(FrappeTestCase):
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

	def test_signature_doctypes_are_renamed_before_the_sign_template(self):
		"""On production pulse_gestor's patch runs before assinatura_eletronica's s01: it must run that rename first."""
		calls = []
		original = patch.frappe.rename_doc
		patch.frappe.rename_doc = lambda *args, **kwargs: calls.append(args[:3])
		try:
			patch._rename_signature_doctypes_first()
		finally:
			patch.frappe.rename_doc = original
		# Already renamed on this site: the call is a no-op (no rename_doc), and it must not raise.
		self.assertEqual(calls, [])

	def test_execute_starts_with_the_signature_rename(self):
		order = []
		originals = (patch._rename_signature_doctypes_first, patch.sign_template_doctype)
		patch._rename_signature_doctypes_first = lambda: order.append("assinatura s01")
		patch.sign_template_doctype = lambda: order.append("template doctype") or None
		try:
			patch.execute()
		finally:
			patch._rename_signature_doctypes_first, patch.sign_template_doctype = originals
		self.assertEqual(order[:2], ["assinatura s01", "template doctype"])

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
		self.assertTrue(patch._exists_exactly(MEETING))
		self.assertFalse(patch._exists_exactly(MEETING.lower()))
		self.assertFalse(patch._exists_exactly("Gestor Committée Meeting"))

	def test_link_and_table_options_point_to_new_names(self):
		expected = {
			(MEETING, "membros_comissao"): "Gestor Committee Member",
			(MEETING, "pauta"): "Gestor Committee Meeting Agenda Item",
			(MEETING, "participantes"): "Gestor Committee Meeting Attendee Item",
			("Gestor Committee Member", "membros"): MEMBER_ITEM,
		}
		for (doctype, fieldname), options in expected.items():
			self.assertEqual(
				frappe.get_meta(doctype).get_field(fieldname).options, options, (doctype, fieldname)
			)

	def test_none_is_submittable_or_single(self):
		for _old, new in patch.RENAMES:
			meta = frappe.get_meta(new)
			self.assertFalse(meta.is_submittable, new)
			self.assertFalse(meta.issingle, new)

	def test_json_values_are_replaced_only_on_exact_match_and_never_in_labels(self):
		mapping = dict(patch.RENAMES)
		changed, data = patch._replace_values(
			[
				{"link_to": OLD_MEETING, "label": OLD_MEETING},
				{"type": "card", "data": {"card_name": OLD_MEETING}},
				[OLD_MEETING, "data_reuniao", "Timespan", "this month"],
				"Reuniao de Comissao ordinaria",
			],
			mapping,
		)
		self.assertTrue(changed)
		self.assertEqual(
			data,
			[
				{"link_to": MEETING, "label": OLD_MEETING},
				{"type": "card", "data": {"card_name": OLD_MEETING}},
				[MEETING, "data_reuniao", "Timespan", "this month"],
				"Reuniao de Comissao ordinaria",
			],
		)

	def test_child_rows_follow_the_new_parenttype(self):
		meeting = frappe.get_all(MEETING, pluck="name", limit=1)
		if not meeting:
			self.skipTest("no Gestor Committee Meeting on the site")
		child = frappe.qb.DocType("Gestor Committee Meeting Agenda Item")
		frappe.get_doc(
			{
				"doctype": "Gestor Committee Meeting Agenda Item",
				"parent": meeting[0],
				"parenttype": OLD_MEETING,
				"parentfield": "pauta",
				"assunto": "Teste rename",
				"idx": 999,
			}
		).db_insert()
		patch._move_child_parenttype(OLD_MEETING, MEETING)
		rows = (
			frappe.qb.from_(child)
			.select(child.parenttype)
			.where((child.parent == meeting[0]) & (child.assunto == "Teste rename"))
			.run(pluck=True)
		)
		self.assertEqual(rows, [MEETING])

	def test_sign_template_record_follows_the_doctype_name(self):
		template_doctype = sign_template_doctype()
		if not template_doctype:
			self.skipTest("assinatura_eletronica is not installed")
		self.assertFalse(frappe.get_all(template_doctype, filters={"name": OLD_MEETING}, pluck="name"))
		# the state rename_doc("DocType") leaves: `documento` rewritten, record name still the old one
		frappe.db.delete(template_doctype, {"name": MEETING})
		frappe.get_doc(
			{
				"doctype": template_doctype,
				"name": OLD_MEETING,
				"documento": MEETING,
				"titulo": "Ata",
				"ativo": 1,
			}
		).db_insert()
		patch._rename_sign_template(template_doctype, OLD_MEETING, MEETING)
		self.assertEqual(
			frappe.get_all(template_doctype, filters={"documento": MEETING}, pluck="name"), [MEETING]
		)
		# idempotent: only the new record left, nothing to do
		patch._rename_sign_template(template_doctype, OLD_MEETING, MEETING)
		self.assertEqual(
			frappe.get_all(template_doctype, filters={"documento": MEETING}, pluck="name"), [MEETING]
		)

	def test_both_sign_templates_present_stops_the_patch(self):
		original = patch._template_names
		patch._template_names = lambda template_doctype, old, new: {old, new}
		try:
			with self.assertRaises(frappe.ValidationError):
				patch._check_template_not_both("Sign Template", OLD_MEETING, MEETING)
		finally:
			patch._template_names = original

	def test_signature_hooks_resolve_under_both_names(self):
		profiles = frappe.get_hooks("assinatura_eletronica_perfis")
		recipients = frappe.get_hooks("assinatura_eletronica_destinatarios")
		self.assertEqual(profiles[MEETING], profiles[OLD_MEETING])
		self.assertEqual(recipients[MEMBER_ITEM], recipients[OLD_MEMBER_ITEM])
		from pulse_gestor.signature_profiles import member_item_doctype

		self.assertEqual(member_item_doctype(), MEMBER_ITEM)

	def test_deprecated_module_path_reexports_the_endpoints(self):
		from pulse_gestor.comissoes.doctype.gestor_committee_meeting import gestor_committee_meeting
		from pulse_gestor.comissoes.doctype.reuniao_de_comissao import reuniao_de_comissao

		self.assertIs(reuniao_de_comissao.fetch_members, gestor_committee_meeting.fetch_members)
		self.assertIs(reuniao_de_comissao.send_convocation, gestor_committee_meeting.send_convocation)
		self.assertIn(reuniao_de_comissao.fetch_members, frappe.whitelisted)
		self.assertIn(reuniao_de_comissao.send_convocation, frappe.whitelisted)
