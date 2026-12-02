# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Deprecated module path of `Gestor Daily Risk Classification` (Phase 2 wave 1, ADR-006).

The DocType was `Classificacao de Risco Diaria`. This folder has no JSON, so the model sync ignores it; the module only
keeps the old dotted path of the whitelisted endpoint working (the same function object, so the same whitelist and
permission check) for clients that still call it. Remove after grepping every repository of the set and `pulse_mobile`.
"""

from pulse_gestor.indicadores.doctype.gestor_daily_risk_classification.gestor_daily_risk_classification import (
	GestorDailyRiskClassification as ClassificacaodeRiscoDiaria,
)
from pulse_gestor.indicadores.doctype.gestor_daily_risk_classification.gestor_daily_risk_classification import (
	fetch_protocol_and_levels,
	resolve_protocol_and_levels,
)

__all__ = ["ClassificacaodeRiscoDiaria", "fetch_protocol_and_levels", "resolve_protocol_and_levels"]
