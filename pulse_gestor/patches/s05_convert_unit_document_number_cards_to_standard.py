# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Turn the three Unit Documentation Number Cards into standard module cards.

Up to this release the cards were shipped in `fixtures/number_card.json`, so every migrate deleted and re-inserted them
(losing their creation and any user edit) and stored them as non-standard. They are now standard JSON under
`documentacao_da_unidade/number_card/`. The model sync imports a standard JSON only when its `modified` is newer than
the record's, and the fixture re-insert stamped the record with the time of the last migrate, so a site migrated after
the JSON was written would keep the old non-standard record. This patch imports the JSON of each card whose record is
missing or not standard yet; a card that is already standard is left alone, so the patch is idempotent.
"""

import frappe
from frappe.modules.import_file import import_file_by_path

MODULE = "Documentacao da Unidade"
NUMBER_CARDS = (
	"Gestor Total Documents",
	"Gestor Valid Documents",
	"Gestor Expired Documents",
)


def execute():
	for name in NUMBER_CARDS:
		if frappe.db.get_value("Number Card", name, "is_standard"):
			continue
		folder = frappe.scrub(name)
		import_file_by_path(
			frappe.get_module_path(MODULE, "number_card", folder, f"{folder}.json"), force=True
		)
		print(f"Number Card {name}: imported as standard ({MODULE})")
