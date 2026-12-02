# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Phase 2, wave 1: rename the ten Indicadores DocTypes to the `Gestor` domain prefix (ADR-006).

Runs in [pre_model_sync], after the legacy renames (`v0_2_6_rename_indicadores_doctypes`,
`v0_9_0_atendimento_medico_diario`): the DocType folders are already renamed in the repository, so the model sync that
follows updates the renamed records instead of creating empty tables next to the old ones.

`frappe.rename_doc("DocType", ...)` renames the table, the DocField/DocPerm rows, the Link/Table options (DocField,
Custom Field, Property Setter), the `parent` of the child rows, Custom DocPerm, every value of a Link-to-DocType field
(Version, Comment, File, ToDo, Report, Number Card, Dashboard Chart, Notification, Data Import, Kanban Board...) and the
Dynamic Link type columns (Workspace links and shortcuts). This patch also handles what it does not rewrite, or does not
rewrite in every order of renames:

- `parenttype` of the child rows of each renamed parent (explicit pass for every Table field, see ADR-007 of
  `assinatura_eletronica`, where rename_doc left child rows under the old parenttype);
- `__UserSettings` rows (list/report view settings, keyed by the DocType name);
- `List View Settings` records (named after the DocType);
- `__global_search` rows (keyed by the DocType name);
- `Deleted Document.deleted_doctype` (a Data field);
- string values equal to an old name inside JSON fields: Workspace `content`, saved Report `json`, Number Card and
  Dashboard Chart `filters_json`/`dynamic_filters_json`;
- free text (Server Script, Client Script, Notification, query Report): not rewritten, only listed in the output for
  manual review on the site.

There are no Singles and no Password fields among these DocTypes, so `tabSingles` and `__Auth` need nothing.
Fieldnames, naming series (`ATD-`, `CRD-`, `UEV-`, `UPV-`), docstatus and `amended_from` values live in the rows and are
kept by the table rename.

Idempotent: a DocType is renamed only when the old name exists exactly and the new one does not; when only the new one
exists the step is skipped; when both exist the patch stops (a manual merge is needed). The follow-up steps only move
rows that still carry an old name.
"""

import json

import frappe

# Child tables first, then parents; rename_doc works in either order, the explicit parenttype pass covers both.
RENAMES = (
	("Atendimento Medico Diario Especialidade", "Gestor Daily Medical Attendance Specialty Item"),
	("Classificacao Diaria Nivel", "Gestor Daily Risk Classification Level Item"),
	("Protocolo Nivel", "Gestor Triage Protocol Level Item"),
	("Vigencia Especialidade", "Gestor Unit Specialty Period Item"),
	("Especialidade", "Gestor Medical Specialty"),
	("Protocolo de Triagem", "Gestor Triage Protocol"),
	("Unidade Protocolo Vigencia", "Gestor Unit Triage Protocol Period"),
	("Unidade Especialidade Vigencia", "Gestor Unit Specialty Period"),
	("Classificacao de Risco Diaria", "Gestor Daily Risk Classification"),
	("Atendimento Medico Diario", "Gestor Daily Medical Attendance"),
)

# JSON fields whose string values may be a DocType name; only exact values are replaced, never substrings.
JSON_FIELDS = (
	("Workspace", "content"),
	("Report", "json"),
	("Number Card", "filters_json"),
	("Number Card", "dynamic_filters_json"),
	("Dashboard Chart", "filters_json"),
	("Dashboard Chart", "dynamic_filters_json"),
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
	developer_mode = frappe.conf.get("developer_mode")
	# In developer mode rename_doc re-saves DocTypes whose fields point to the old name, which would export JSON
	# files under the old folder names into the app. The files are already renamed in the repository.
	frappe.local.conf.developer_mode = 0
	try:
		for old, new in RENAMES:
			_rename_doctype(old, new)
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


def _exists_exactly(name):
	"""Exact (accent- and case-sensitive) DocType existence: the table collation ignores both, BINARY does not."""
	return bool(frappe.db.sql("SELECT 1 FROM `tabDocType` WHERE BINARY name = BINARY %s", name))


def _rename_doctype(old, new):
	old_exists = _exists_exactly(old)
	new_exists = _exists_exactly(new)
	if old_exists and new_exists:
		frappe.throw(
			f"Both DocTypes {old!r} and {new!r} exist; merge them by hand before running this patch again."
		)
	if old_exists:
		frappe.rename_doc("DocType", old, new, force=True, show_alert=False, rebuild_search=False)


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
		pairs = {k: _replace_values(v, mapping) for k, v in value.items()}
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
					f"s02_rename_indicator_doctypes: review {doctype} {name!r} ({fieldname}): {old!r} -> {new!r}"
				)
