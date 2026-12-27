# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Latest meeting of each committee type on the committees dashboard."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, get_datetime, now_datetime

from pulse_gestor.comissoes.dashboard import MEETING, _last_meeting_by_type


def create_meeting(name, committee_type, date):
	"""Straight to the table: only the type and the date matter here."""
	meeting = frappe.new_doc(MEETING)
	meeting.update({"name": name, "tipo_comissao": committee_type, "data_reuniao": date})
	meeting.set_user_and_timestamp()
	meeting.db_insert()


class TestLastMeetingByType(FrappeTestCase):
	def test_latest_past_meeting_of_each_type(self):
		now = now_datetime().replace(microsecond=0)
		dates = {days: add_days(now, days) for days in (-40, -10, -5, 5)}
		for name, committee_type, days in (
			("REU-TESTE-1", "Tipo Teste A", -10),
			("REU-TESTE-2", "Tipo Teste A", -40),
			("REU-TESTE-3", "Tipo Teste A", 5),
			("REU-TESTE-4", "Tipo Teste B", -5),
			("REU-TESTE-5", "Tipo Teste C", 5),
		):
			create_meeting(name, committee_type, dates[days])
		latest = _last_meeting_by_type()
		self.assertEqual(get_datetime(latest["Tipo Teste A"]), dates[-10])
		self.assertEqual(get_datetime(latest["Tipo Teste B"]), dates[-5])
		self.assertNotIn("Tipo Teste C", latest)
