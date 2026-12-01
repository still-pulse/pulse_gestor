# Copyright (c) 2026, Still Pulse and contributors
# For license information, please see license.txt

"""Whitelisted methods need type hints (Frappe semgrep rule missing-argument-type-hint)."""

import inspect

from frappe.tests.utils import FrappeTestCase

from pulse_gestor.comissoes import dashboard
from pulse_gestor.comissoes.doctype.reuniao_de_comissao import reuniao_de_comissao
from pulse_gestor.indicadores.doctype.atendimento_medico_diario import atendimento_medico_diario
from pulse_gestor.indicadores.doctype.classificacao_de_risco_diaria import classificacao_de_risco_diaria

METHODS = (
	dashboard.card_upcoming_meetings,
	dashboard.card_expiring_terms,
	dashboard.card_committees_without_meeting,
	dashboard.card_average_attendance,
	dashboard.upcoming_meetings,
	reuniao_de_comissao.fetch_members,
	reuniao_de_comissao.send_convocation,
	atendimento_medico_diario.fetch_validity_and_specialties,
	classificacao_de_risco_diaria.fetch_protocol_and_levels,
)


class TestWhitelistArgumentHints(FrappeTestCase):
	def test_every_argument_has_a_type_hint(self):
		for method in METHODS:
			function = inspect.unwrap(method)
			for name, parameter in inspect.signature(function).parameters.items():
				with self.subTest(method=function.__qualname__, argument=name):
					self.assertIsNot(parameter.annotation, inspect.Parameter.empty)

	def test_cards_accept_filters_as_json_text_or_dict(self):
		# Frappe sends the Number Card `filters` as a JSON string; internal calls may pass a dict.
		for filters in (None, "{}", {}):
			with self.subTest(filters=filters):
				self.assertIn("value", dashboard.card_average_attendance(filters=filters))
				self.assertIn("value", dashboard.card_committees_without_meeting(filters=filters))

	def test_upcoming_meetings_accepts_limit_sent_as_text(self):
		self.assertLessEqual(len(dashboard.upcoming_meetings(limit="3")), 3)
		self.assertIsInstance(dashboard.upcoming_meetings(limit=2), list)
