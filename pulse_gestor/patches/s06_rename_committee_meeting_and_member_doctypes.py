# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2, wave 3: rename the committee meeting and member DocTypes to the `Gestor` prefix (ADR-008).

Same pattern as `s04_rename_committee_and_unit_document_doctypes` (ADR-007). Runs in [pre_model_sync]: the DocType
folders are already renamed in the repository, so the model sync that follows updates the renamed records instead of
creating empty tables next to the old ones.

`frappe.rename_doc("DocType", ...)` renames the table, the DocField/DocPerm rows, the Link/Table options (DocField,
Custom Field, Property Setter), the `parent` of the DocType's own child rows, Custom DocPerm, every value of a
Link-to-DocType field and the Dynamic Link type columns (Workspace links and shortcuts). In `assinatura_eletronica` that
covers `Sign Process.reference_doctype`, `Sign Dispatch.reference_doctype`, `Sign Signer Item.tipo_parte`,
`Sign Template Signer Item.tipo_parte` and `Sign Template.documento`. This patch also handles what it does not rewrite:

- the `Sign Template` record of the meeting: the template is named `field:documento`, so rename_doc rewrites
  `documento` but leaves the record name `Reuniao de Comissao`; `obter_modelo("Gestor Committee Meeting")` and the
  `after_migrate` seed look the template up by the new name and would try to insert a second one (unique `documento`).
  The record is renamed (with its signer rows and every Link to it) when the old name exists exactly and the new one
  does not; the patch stops before any rename when both exist;
- `parenttype` of the child rows of each renamed parent (explicit pass for every Table field);
- `__UserSettings` rows, `List View Settings` records and `__global_search` rows (keyed by the DocType name);
- `Deleted Document.deleted_doctype` (a Data field);
- string values equal to an old name inside JSON fields (Workspace `content`, saved Report `json`, Number Card and
  Dashboard Chart filters); values of keys that name a Workspace block by its label are never replaced;
- free text (Server Script, Client Script, Notification, query Report): not rewritten, only listed in the output;
- the registry cache of `assinatura_eletronica` (`perfil.limpar_cache_do_registro`), when that app is installed.

Order of apps: `[pre_model_sync]` patches run in the site's `installed_apps` order, and on production
`pulse_gestor` comes before `assinatura_eletronica`. The Sign Template rename below loads the template and its child
rows with the controllers of `assinatura_eletronica`, which already use the Phase 2 names, so the old DocTypes must be
renamed first. The patch therefore runs `assinatura_eletronica.patches.s01_rename_sign_doctypes` itself (idempotent,
a no-op once the DocTypes carry the new names) before anything else; Frappe then runs it again, harmlessly, when it
reaches that app.

None of the five DocTypes is submittable, none is a Single and none has a Password field. Fieldnames and the naming
(`RC-.YYYY.-.#####`, `field:mandato_comissao`) are kept: the series name does not contain the DocType name, so its
`tabSeries` counter keeps working.

Idempotent: a DocType is renamed only when the old name exists exactly and the new one does not; when only the new one
exists the step is skipped; when both exist the patch stops (a manual merge is needed). The follow-up steps only move
rows that still carry an old name.
"""

import json

import frappe

from pulse_gestor.signature_names import clear_cache as clear_signature_names_cache
from pulse_gestor.signature_names import sign_template_doctype

# Child tables first, then parents; rename_doc works in either order, the explicit parenttype pass covers both.
RENAMES = (
	("Comissao Pauta Item", "Gestor Committee Meeting Agenda Item"),
	("Comissao Reuniao Participante", "Gestor Committee Meeting Attendee Item"),
	("Comissao Membro", "Gestor Committee Member Item"),
	("Membros de Comissao", "Gestor Committee Member"),
	("Reuniao de Comissao", "Gestor Committee Meeting"),
)

# Signature templates are named after the DocType they sign (`field:documento`).
SIGN_TEMPLATE_RENAMES = (("Reuniao de Comissao", "Gestor Committee Meeting"),)

# JSON fields whose string values may be a DocType name; only exact values are replaced, never substrings.
JSON_FIELDS = (
	("Workspace", "content"),
	("Report", "json"),
	("Number Card", "filters_json"),
	("Number Card", "dynamic_filters_json"),
	("Dashboard Chart", "filters_json"),
	("Dashboard Chart", "dynamic_filters_json"),
)

# Keys of Workspace `content` blocks that point to a label or a record name, never to a DocType.
LABEL_KEYS = frozenset(
	(
		"card_name",
		"shortcut_name",
		"chart_name",
		"number_card_name",
		"quick_list_name",
		"custom_block_name",
		"onboarding_name",
		"label",
	)
)

# Free-text fields that rename_doc never rewrites: listed for manual review, never edited here.
FREE_TEXT = (
	("Server Script", "script"),
	("Client Script", "script"),
	("Notification", "condition"),
	("Notification", "message"),
	("Notification", "subject"),
	("Report", "query"),
	("Report", "report_script"),
)


def execute():
	_rename_signature_doctypes_first()
	clear_signature_names_cache()
	template_doctype = sign_template_doctype()
	for old, new in RENAMES:
		_check_not_both(old, new)
	for old, new in SIGN_TEMPLATE_RENAMES:
		_check_template_not_both(template_doctype, old, new)

	developer_mode = frappe.conf.get("developer_mode")
	# In developer mode rename_doc re-saves DocTypes whose fields point to the old name, which would export JSON
	# files under the old folder names into the app. The files are already renamed in the repository.
	frappe.local.conf.developer_mode = 0
	try:
		for old, new in RENAMES:
			_rename_doctype(old, new)
		for old, new in SIGN_TEMPLATE_RENAMES:
			_rename_sign_template(template_doctype, old, new)
	finally:
		frappe.local.conf.developer_mode = developer_mode

	for old, new in RENAMES:
		_move_child_parenttype(old, new)
		_move_user_settings(old, new)
		_move_list_view_settings(old, new)
		_move_global_search(old, new)
		_move_deleted_documents(old, new)
	for doctype, fieldname in JSON_FIELDS:
		_rewrite_json_values(doctype, fieldname)
	_report_free_text()
	frappe.clear_cache()
	_clear_signature_registry()


def _rename_signature_doctypes_first():
	"""Apply the `assinatura_eletronica` Phase 2 rename before touching its Sign Template (see the module docstring)."""
	if "assinatura_eletronica" not in frappe.get_installed_apps():
		return
	try:
		from assinatura_eletronica.patches.s01_rename_sign_doctypes import execute as rename_sign_doctypes
	except ImportError:
		return
	rename_sign_doctypes()


def _exists_exactly(name):
	"""Exact (accent- and case-sensitive) DocType existence: the table collation ignores both, BINARY does not."""
	return bool(frappe.db.sql("SELECT 1 FROM `tabDocType` WHERE BINARY name = BINARY %s", name))


def _check_not_both(old, new):
	if _exists_exactly(old) and _exists_exactly(new):
		frappe.throw(
			f"Both DocTypes {old!r} and {new!r} exist; merge them by hand before running this patch again."
		)


def _rename_doctype(old, new):
	_check_not_both(old, new)
	if _exists_exactly(old):
		frappe.rename_doc("DocType", old, new, force=True, show_alert=False, rebuild_search=False)


def _template_names(template_doctype, old, new):
	"""Exact names (compared in Python: the database collation ignores accents and case)."""
	if not template_doctype or not frappe.db.table_exists(template_doctype, cached=False):
		return set()
	return set(frappe.get_all(template_doctype, filters={"name": ["in", [old, new]]}, pluck="name")) & {
		old,
		new,
	}


def _check_template_not_both(template_doctype, old, new):
	if {old, new} <= _template_names(template_doctype, old, new):
		frappe.throw(
			f"Both {template_doctype} records {old!r} and {new!r} exist; merge them by hand before running this "
			"patch again."
		)


def _rename_sign_template(template_doctype, old, new):
	"""rename_doc on the DocType rewrote `documento`; the record name (`field:documento`) must follow it."""
	names = _template_names(template_doctype, old, new)
	if old in names and new not in names:
		frappe.rename_doc(template_doctype, old, new, force=True, show_alert=False, rebuild_search=False)


def _clear_signature_registry():
	"""assinatura_eletronica caches the DocTypes it can sign (Redis and request); drop it so the new names apply."""
	if "assinatura_eletronica" not in frappe.get_installed_apps():
		return
	try:
		from assinatura_eletronica.perfil import limpar_cache_do_registro
	except ImportError:
		return
	limpar_cache_do_registro()


def _table_fields(parent):
	"""(fieldname, child DocType) of the Table fields of `parent`, standard and custom, as stored in the database."""
	fields = frappe.get_all(
		"DocField",
		filters={"parent": parent, "fieldtype": ["in", frappe.model.table_fields]},
		fields=["fieldname", "options"],
	)
	fields += frappe.get_all(
		"Custom Field",
		filters={"dt": parent, "fieldtype": ["in", frappe.model.table_fields]},
		fields=["fieldname", "options"],
	)
	return [(f.fieldname, f.options) for f in fields if f.options]


def _move_child_parenttype(old, new):
	"""Child rows of a renamed parent must carry the new `parenttype`, whatever order the renames ran in."""
	if not _exists_exactly(new):
		return
	for _fieldname, child in _table_fields(new):
		if not frappe.db.table_exists(child, cached=False):
			continue
		table = frappe.qb.DocType(child)
		frappe.qb.update(table).set(table.parenttype, new).where(table.parenttype == old).run()


def _move_user_settings(old, new):
	"""List/report view settings are keyed by DocType name; keep each user's settings unless already re-created."""
	frappe.db.sql(
		"""
		update `__UserSettings` o
		set o.`doctype` = %(new)s
		where o.`doctype` = %(old)s
		and not exists (
			select 1 from (select `user` from `__UserSettings` where `doctype` = %(new)s) n where n.`user` = o.`user`
		)
		""",
		{"old": old, "new": new},
	)
	frappe.db.sql("delete from `__UserSettings` where `doctype` = %(old)s", {"old": old})


def _move_list_view_settings(old, new):
	"""`List View Settings` is named after the DocType it configures."""
	existing = frappe.get_all("List View Settings", filters={"name": ["in", [old, new]]}, pluck="name")
	if old in existing and new not in existing:
		frappe.rename_doc("List View Settings", old, new, force=True, show_alert=False, rebuild_search=False)


def _move_global_search(old, new):
	"""Global search rows are keyed by DocType name; the next save of each record re-indexes it anyway."""
	if "__global_search" in frappe.db.get_tables(cached=False):
		frappe.db.sql(
			"update `__global_search` set `doctype` = %(new)s where `doctype` = %(old)s",
			{"old": old, "new": new},
		)


def _move_deleted_documents(old, new):
	"""`deleted_doctype` is a Data field, so rename_doc skips it; restoring a deleted record needs the new name."""
	for name in frappe.get_all("Deleted Document", filters={"deleted_doctype": old}, pluck="name"):
		frappe.db.set_value("Deleted Document", name, "deleted_doctype", new, update_modified=False)


def _rewrite_json_values(doctype, fieldname):
	"""Replace JSON string values equal to an old DocType name (exact match only, never substrings)."""
	if not frappe.db.has_column(doctype, fieldname):
		return
	mapping = dict(RENAMES)
	seen = set()
	for old, _new in RENAMES:
		for row in frappe.get_all(
			doctype, filters={fieldname: ["like", f"%{old}%"]}, fields=["name", fieldname]
		):
			if row.name in seen:
				continue
			seen.add(row.name)
			try:
				data = json.loads(row.get(fieldname) or "null")
			except ValueError:
				continue
			changed, data = _replace_values(data, mapping)
			if changed:
				frappe.db.set_value(
					doctype, row.name, fieldname, json.dumps(data, ensure_ascii=False), update_modified=False
				)


def _replace_values(value, mapping):
	if isinstance(value, str):
		return (value in mapping), mapping.get(value, value)
	if isinstance(value, list):
		pairs = [_replace_values(v, mapping) for v in value]
		return any(c for c, _v in pairs), [v for _c, v in pairs]
	if isinstance(value, dict):
		pairs = {
			k: ((False, v) if k in LABEL_KEYS else _replace_values(v, mapping)) for k, v in value.items()
		}
		return any(c for c, _v in pairs.values()), {k: v for k, (_c, v) in pairs.items()}
	return False, value


def _report_free_text():
	"""Print, without editing, the free-text records that still cite an old name (fix them by hand on the site)."""
	for doctype, fieldname in FREE_TEXT:
		if not frappe.db.has_column(doctype, fieldname):
			continue
		for old, new in RENAMES:
			for name in frappe.get_all(doctype, filters={fieldname: ["like", f"%{old}%"]}, pluck="name"):
				print(
					f"s06_rename_committee_meeting_and_member_doctypes: review {doctype} {name!r} ({fieldname}): "
					f"{old!r} -> {new!r}"
				)
