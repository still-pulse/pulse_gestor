# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Name of an ``assinatura_eletronica`` DocType on this site, before or after that app's Phase 2 rename.

``assinatura_eletronica`` is optional and renames its DocTypes in Phase 2 (owner-approved map, 2026-12-01; e.g.
``Modelo de Assinatura`` -> ``Sign Template``). Until every site has migrated, the code here resolves the name at
runtime instead of hard-coding either one. Nothing is imported from ``assinatura_eletronica``.
"""

from __future__ import annotations

import frappe

# Phase 2 names used by this app (new -> old).
SIGN_TEMPLATE = "Sign Template"
OLD_SIGN_TEMPLATE = "Modelo de Assinatura"

_CACHE_KEY = "pulse_gestor_signature_doctypes"


def signature_doctype(new: str, old: str) -> str | None:
	"""The existing DocType name (``new`` first, then ``old``), or None when neither exists. Cached per request."""
	cache = getattr(frappe.local, _CACHE_KEY, None)
	if cache is None:
		cache = {}
		setattr(frappe.local, _CACHE_KEY, cache)
	key = (new, old)
	if key not in cache:
		cache[key] = next((name for name in (new, old) if frappe.db.exists("DocType", name)), None)
	return cache[key]


def sign_template_doctype() -> str | None:
	"""``Sign Template`` or ``Modelo de Assinatura``, whichever exists (also a Jinja method of the print formats)."""
	return signature_doctype(SIGN_TEMPLATE, OLD_SIGN_TEMPLATE)


def clear_cache() -> None:
	if getattr(frappe.local, _CACHE_KEY, None) is not None:
		setattr(frappe.local, _CACHE_KEY, None)
