# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Name of the ``integracoes_customizadas`` WhatsApp template DocType, before or after that app's rename.

``integracoes_customizadas`` is a weak, guarded dependency and renames ``Modelo WhatsApp`` -> ``Integ WhatsApp
Template`` in Phase 2 wave 6 (owner-approved map, 2026-12-27). Nothing is imported from it.
"""

from __future__ import annotations

import frappe


def whatsapp_template_doctype() -> str | None:
	"""``Integ WhatsApp Template`` or ``Modelo WhatsApp``, whichever exists, else None."""
	names = ("Integ WhatsApp Template", "Modelo WhatsApp")
	return next((name for name in names if frappe.db.exists("DocType", name)), None)
