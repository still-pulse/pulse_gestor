import frappe
from frappe.tests.utils import FrappeTestCase

from pulse_gestor.patrimonio.report.gestor_asset_list.gestor_asset_list import execute as asset_list
from pulse_gestor.patrimonio.report.gestor_assets_by_location.gestor_assets_by_location import (
	execute as assets_by_location,
)
from pulse_gestor.patrimonio.report.utils import (
	ASSETS_SQL,
	ASSETS_SQL_V16,
	CONDITION_FIELD,
	CONTROL_NUMBER_FIELD,
	MUNICIPAL_ASSET_NUMBER_FIELD,
	USAGE_FIELD,
	fetch_assets,
)

COMPANY_A = "Empresa A de Teste"
COMPANY_B = "Empresa B de Teste"


def create_location(name, company):
	"""Create the Location without requiring the real Company: the reports only compare the stored name."""
	location = frappe.get_doc({"doctype": "Location", "location_name": name, "custom_empresa": company})
	location.flags.ignore_links = True
	return location.insert(ignore_permissions=True)


def purchase_amount_field():
	"""ERPNext v16 renamed the field."""
	fields = ("net_purchase_amount", "gross_purchase_amount")
	return next(field for field in fields if frappe.get_meta("Asset").has_field(field))


def create_asset(name, company, location, **fields):
	"""Write a submitted Asset straight to the table, without ERPNext's accounting chain (not under test)."""
	asset = frappe.get_doc(
		{
			"doctype": "Asset",
			"name": name,
			"asset_name": name,
			"company": company,
			"location": location,
			"status": "Submitted",
			"docstatus": 1,
			purchase_amount_field(): 100,
			**fields,
		}
	)
	asset.set_user_and_timestamp()
	asset.db_insert()
	return asset


class TestAssetReports(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		# FrappeTestCase only rolls the database back at the end of the class, not between tests: creating the
		# records once here avoids DuplicateEntryError (fixed names) from the second test on.
		super().setUpClass()
		cls.location_a = create_location("Local A de Teste", COMPANY_A).name
		cls.location_b = create_location("Local B de Teste", COMPANY_B).name
		create_asset("PAT-TESTE-A", COMPANY_A, cls.location_a)
		create_asset("PAT-TESTE-B", COMPANY_B, cls.location_b)

	def test_filters_by_company(self):
		rows = asset_list({"empresa": COMPANY_A})[1]
		self.assertEqual([r.ativo for r in rows], ["PAT-TESTE-A"])
		self.assertTrue(all(r.empresa == COMPANY_A for r in rows))

	def test_location_of_another_company_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			asset_list({"empresa": COMPANY_B, "localizacao": self.location_a})

	def test_location_of_the_same_company_is_accepted(self):
		rows = asset_list({"empresa": COMPANY_A, "localizacao": self.location_a})[1]
		self.assertEqual([r.ativo for r in rows], ["PAT-TESTE-A"])

	def test_groups_assets_under_location(self):
		rows = assets_by_location({})[1]
		groups = {r["id"]: r for r in rows if r["indent"] == 0}
		for row in rows:
			if row["indent"] == 1:
				self.assertIn(row["parent"], groups)
		self.assertEqual(
			sum(g["quantidade"] for g in groups.values()),
			sum(1 for r in rows if r["indent"] == 1),
		)


class TestStaticAssetQuery(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		location = create_location("Local Filtros de Teste", COMPANY_A).name
		for name, category, status, usage, condition in (
			("PAT-FILTRO-1", "Cat Teste 1", "Submitted", "Em uso", "Bom"),
			("PAT-FILTRO-2", "Cat Teste 2", "In Location", "Ocioso", "Ruim"),
		):
			create_asset(
				name,
				COMPANY_A,
				location,
				asset_category=category,
				status=status,
				**{USAGE_FIELD: usage, CONDITION_FIELD: condition},
			)

	def names(self, **filters):
		return sorted(r.ativo for r in fetch_assets({"empresa": COMPANY_A, **filters}))

	def test_each_filter_narrows_the_result(self):
		self.assertEqual(self.names(), ["PAT-FILTRO-1", "PAT-FILTRO-2"])
		self.assertEqual(self.names(categoria="Cat Teste 2"), ["PAT-FILTRO-2"])
		self.assertEqual(self.names(status="Submitted"), ["PAT-FILTRO-1"])
		self.assertEqual(self.names(utilizacao="Ocioso"), ["PAT-FILTRO-2"])
		self.assertEqual(self.names(conservacao="Bom"), ["PAT-FILTRO-1"])

	def test_combined_and_empty_filters(self):
		self.assertEqual(self.names(categoria="Cat Teste 1", conservacao="Ruim"), [])
		self.assertEqual(self.names(categoria="", status="", utilizacao="", conservacao=""), self.names())

	def test_field_constants_are_in_the_query(self):
		for name in (CONTROL_NUMBER_FIELD, MUNICIPAL_ASSET_NUMBER_FIELD, USAGE_FIELD, CONDITION_FIELD):
			self.assertIn(f"`{name}`", ASSETS_SQL)
		self.assertNotIn("{", ASSETS_SQL)

	def test_purchase_amount_comes_from_the_field_of_the_installed_erpnext(self):
		self.assertEqual({r.valor_aquisicao for r in fetch_assets({"empresa": COMPANY_A})}, {100})
		self.assertNotIn("gross_purchase_amount", ASSETS_SQL_V16)
