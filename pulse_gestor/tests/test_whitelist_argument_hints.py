# Copyright (c) 2026, Still Pulse and contributors
# For license information, please see license.txt

"""Whitelisted methods need type hints (Frappe semgrep rule missing-argument-type-hint)."""

import inspect

from frappe.tests.utils import FrappeTestCase

from pulse_gestor.comissoes import dashboard
from pulse_gestor.comissoes.doctype.gestor_committee_meeting import gestor_committee_meeting
from pulse_gestor.indicadores.doctype.gestor_daily_medical_attendance import gestor_daily_medical_attendance
from pulse_gestor.indicadores.doctype.gestor_daily_risk_classification import gestor_daily_risk_classification

METHODS = (
	dashboard.card_upcoming_meetings,
	dashboard.card_expiring_terms,
	dashboard.card_committees_without_meeting,
	dashboard.card_average_attendance,
	dashboard.upcoming_meetings,
	gestor_committee_meeting.fetch_members,
	gestor_committee_meeting.send_convocation,
	gestor_daily_medical_attendance.fetch_validity_and_specialties,
	gestor_daily_risk_classification.fetch_protocol_and_levels,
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
