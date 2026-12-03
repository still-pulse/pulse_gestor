# Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
# For license information, please see license.txt

"""Patch `s03_sync_indicator_naming_series`: counters are raised to the highest existing suffix, never lowered, and a
second run changes nothing."""

from uuid import uuid4

import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.patches import s03_sync_indicator_naming_series as patch


def _counter(prefix):
	series = frappe.qb.DocType("Series")
	rows = frappe.qb.from_(series).select(series.current).where(series.name == prefix).run()
	return rows[0][0] if rows else None


def _set_counter(prefix, value):
	series = frappe.qb.DocType("Series")
	frappe.qb.from_(series).delete().where(series.name == prefix).run()
	frappe.qb.into(series).columns("name", "current").insert(prefix, value).run()


class TestSyncIndicatorNamingSeries(FrappeTestCase):
	def setUp(self):
		self.code = f"ZT{uuid4().hex[:6].upper()}"
		self.series_format = f"{self.code}-.YYYY.-.#####"
		self.prefix = f"{self.code}-2026-"
		self.names = [f"{self.prefix}00005", f"{self.prefix}00118", f"{self.prefix}00118-1", "other-00999"]

	def test_formats_come_from_the_doctype_json(self):
		self.assertEqual(patch.naming_formats("Gestor Daily Medical Attendance"), ["ATD-.YYYY.-.#####"])
		self.assertEqual(patch.naming_formats("Gestor Daily Risk Classification"), ["CRD-.YYYY.-.#####"])
		self.assertEqual(patch.naming_formats("Gestor Medical Specialty"), [])

	def test_groups_by_prefix_and_ignores_amendments(self):
		names = [*self.names, f"{self.code}-2025-00007"]
		self.assertEqual(
			patch.max_suffix_by_prefix(names, self.series_format),
			{self.prefix: 118, f"{self.code}-2025-": 7},
		)

	def test_low_counter_is_raised(self):
		_set_counter(self.prefix, 3)
		self.assertEqual(patch.sync_series(self.names, self.series_format), [(self.prefix, 3, 118)])
		self.assertEqual(_counter(self.prefix), 118)
		self.assertEqual(patch.sync_series(self.names, self.series_format), [])
		self.assertEqual(_counter(self.prefix), 118)

	def test_missing_counter_is_created(self):
		self.assertIsNone(_counter(self.prefix))
		self.assertEqual(patch.sync_series(self.names, self.series_format), [(self.prefix, None, 118)])
		self.assertEqual(_counter(self.prefix), 118)

	def test_higher_counter_is_never_lowered(self):
		_set_counter(self.prefix, 200)
		self.assertEqual(patch.sync_series(self.names, self.series_format), [])
		self.assertEqual(_counter(self.prefix), 200)

	def test_execute_is_idempotent(self):
		patch.execute()
		series = frappe.qb.DocType("Series")
		before = frappe.qb.from_(series).select(series.name, series.current).orderby(series.name).run()
		patch.execute()
		after = frappe.qb.from_(series).select(series.name, series.current).orderby(series.name).run()
		self.assertEqual(before, after)
