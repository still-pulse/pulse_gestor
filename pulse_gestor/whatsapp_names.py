# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Name of an ``integracoes_customizadas`` WhatsApp DocType on this site, before or after that app's rename.

``integracoes_customizadas`` is optional (a weak, guarded dependency) and renames its WhatsApp DocTypes in Phase 2
(owner-approved map, 2026-12-27; e.g. ``Modelo WhatsApp`` -> ``Integ WhatsApp Template``). The apps may be deployed in
any order, so until every site has migrated the code here resolves the name at runtime instead of hard-coding either
one. The fieldnames of those DocTypes do not change. Nothing is imported from ``integracoes_customizadas``.
"""

from __future__ import annotations

import frappe

# Phase 2 names used by this app (new -> old).
WHATSAPP_TEMPLATE = "Integ WhatsApp Template"
OLD_WHATSAPP_TEMPLATE = "Modelo WhatsApp"

_CACHE_KEY = "pulse_gestor_whatsapp_doctypes"


def whatsapp_doctype(new: str, old: str) -> str | None:
	"""The existing DocType name (``new`` first, then ``old``), or None when neither exists. Cached per request."""
	cache = getattr(frappe.local, _CACHE_KEY, None)
	if cache is None:
		cache = {}
		setattr(frappe.local, _CACHE_KEY, cache)
	key = (new, old)
	if key not in cache:
		cache[key] = next((name for name in (new, old) if frappe.db.exists("DocType", name)), None)
	return cache[key]


def whatsapp_template_doctype() -> str | None:
	"""``Integ WhatsApp Template`` or ``Modelo WhatsApp``, whichever exists; None without either (app not installed)."""
	return whatsapp_doctype(WHATSAPP_TEMPLATE, OLD_WHATSAPP_TEMPLATE)


def clear_cache() -> None:
	"""Forget the resolved names (e.g. in after_migrate, after the other app may have renamed its DocTypes)."""
	if getattr(frappe.local, _CACHE_KEY, None) is not None:
		setattr(frappe.local, _CACHE_KEY, None)
