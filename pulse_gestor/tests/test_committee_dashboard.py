# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Latest meeting of each committee type on the committees dashboard."""

from unittest.mock import patch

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
	def setUp(self):
		self.addCleanup(frappe.db.rollback)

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

	def test_the_database_returns_one_row_per_type(self):
		now = now_datetime().replace(microsecond=0)
		for number in range(3):
			create_meeting(f"REU-TESTE-{number}", "Tipo Teste A", add_days(now, -number - 1))
		returned = []

		def get_list(*args, **kwargs):
			returned.extend(real_get_list(*args, **kwargs))
			return returned

		real_get_list = frappe.get_list
		with patch.object(frappe, "get_list", get_list):
			_last_meeting_by_type()
		self.assertEqual([row.tipo_comissao for row in returned].count("Tipo Teste A"), 1)
