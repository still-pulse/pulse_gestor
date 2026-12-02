# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Deprecated module path of `Gestor Daily Medical Attendance` (Phase 2 wave 1, ADR-006).

The DocType was `Atendimento Medico Diario`. This folder has no JSON, so the model sync ignores it; the module only
keeps the old dotted path of the whitelisted endpoint working (the same function object, so the same whitelist and
permission check) for clients that still call it. Remove after grepping every repository of the set and `pulse_mobile`.
"""

from pulse_gestor.indicadores.doctype.gestor_daily_medical_attendance.gestor_daily_medical_attendance import (
	GestorDailyMedicalAttendance as AtendimentoMedicoDiario,
)
from pulse_gestor.indicadores.doctype.gestor_daily_medical_attendance.gestor_daily_medical_attendance import (
	fetch_validity_and_specialties,
	resolve_validity_and_specialties,
)

__all__ = ["AtendimentoMedicoDiario", "fetch_validity_and_specialties", "resolve_validity_and_specialties"]
