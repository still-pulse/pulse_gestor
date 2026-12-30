"""Rename the app-owned Notifications before fixture synchronization."""

import frappe

RENAMES = (
	("Documento da Unidade a Vencer", "Gestor Unit Document Expiring"),
	("Documento da Unidade Vencido", "Gestor Unit Document Expired"),
)


def _exists_exactly(name):
	return name in frappe.get_all("Notification", filters={"name": name}, pluck="name")


def execute():
	# Check every pair before changing anything. Do not merge unrelated configurations.
	for old, new in RENAMES:
		if _exists_exactly(old) and frappe.db.exists("Notification", new):
			frappe.throw(f"Cannot rename Notification {old}: target {new} already exists.")

	for old, new in RENAMES:
		if _exists_exactly(old):
			frappe.rename_doc("Notification", old, new, force=True, show_alert=False, rebuild_search=False)
