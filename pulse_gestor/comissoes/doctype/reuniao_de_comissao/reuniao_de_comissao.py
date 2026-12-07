# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Deprecated module path of `Gestor Committee Meeting` (Phase 2 wave 3, ADR-008).

The DocType was `Reuniao de Comissao`. This folder has no JSON, so the model sync ignores it; the module only keeps the
old dotted paths of the whitelisted endpoints working (the same function objects, so the same whitelist and permission
checks) for clients that still call them (cached form assets). Remove after grepping every repository of the set and
`pulse_mobile`.
"""

from pulse_gestor.comissoes.doctype.gestor_committee_meeting.gestor_committee_meeting import (
	GestorCommitteeMeeting as ReuniaodeComissao,
)
from pulse_gestor.comissoes.doctype.gestor_committee_meeting.gestor_committee_meeting import (
	fetch_members,
	send_convocation,
)

__all__ = ["ReuniaodeComissao", "fetch_members", "send_convocation"]
