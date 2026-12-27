import frappe
from frappe import _

# Custom Fields on Asset (created on the site, with accents in their names).
CONTROL_NUMBER_FIELD = "custom_número_de_controle_bhcl"
MUNICIPAL_ASSET_NUMBER_FIELD = "custom_número_patrimônio_prefeitura"
USAGE_FIELD = "custom_utilização"
CONDITION_FIELD = "custom_estado_de_conservação"


# Static query: every filter is a parameter (`%(x)s IS NULL OR ...`), no SQL built from text. The accented
# names are the ones of the constants above (the test checks that they stay the same).
ASSETS_SQL = """
	SELECT ativo.name AS ativo, ativo.asset_name AS nome_do_bem,
		ativo.`custom_número_de_controle_bhcl` AS controle_bhcl,
		ativo.`custom_número_patrimônio_prefeitura` AS patrimonio_prefeitura,
		ativo.asset_category AS categoria, ativo.item_code AS item,
		ativo.company AS empresa, ativo.location AS localizacao,
		ativo.custodian AS custodiante, colaborador.employee_name AS nome_custodiante,
		ativo.department AS departamento,
		ativo.`custom_utilização` AS utilizacao, ativo.`custom_estado_de_conservação` AS conservacao,
		ativo.status, ativo.purchase_date AS data_aquisicao,
		ativo.gross_purchase_amount AS valor_aquisicao,
		IF(ativo.calculate_depreciation, ativo.value_after_depreciation,
			COALESCE(NULLIF(ativo.total_asset_cost, 0), ativo.gross_purchase_amount)) AS valor_contabil
	FROM `tabAsset` ativo
	LEFT JOIN `tabLocation` local ON local.name = ativo.location
	LEFT JOIN `tabEmployee` colaborador ON colaborador.name = ativo.custodian
	WHERE ativo.docstatus < 2
		AND (%(empresa)s IS NULL OR ativo.company = %(empresa)s)
		AND (%(lft)s IS NULL OR (local.lft >= %(lft)s AND local.rgt <= %(rgt)s))
		AND (%(categoria)s IS NULL OR ativo.asset_category = %(categoria)s)
		AND (%(status)s IS NULL OR ativo.status = %(status)s)
		AND (%(utilizacao)s IS NULL OR ativo.`custom_utilização` = %(utilizacao)s)
		AND (%(conservacao)s IS NULL OR ativo.`custom_estado_de_conservação` = %(conservacao)s)
	ORDER BY ativo.company, ativo.location, ativo.asset_name, ativo.name
"""

# ERPNext v16 renamed `gross_purchase_amount` to `net_purchase_amount`. After an upgrade the old column stays in the
# table and is no longer filled, so the DocType decides, not the database.
ASSETS_SQL_V16 = ASSETS_SQL.replace("gross_purchase_amount", "net_purchase_amount")


def fetch_assets(filters):
	"""Non-cancelled assets filtered by company, location (including sublocations) and status."""
	filters = frappe._dict(filters or {})
	params = {
		"empresa": filters.empresa or None,
		"lft": None,
		"rgt": None,
		"categoria": filters.get("categoria") or None,
		"status": filters.get("status") or None,
		"utilizacao": filters.get("utilizacao") or None,
		"conservacao": filters.get("conservacao") or None,
	}

	if filters.localizacao:
		location = frappe.db.get_value(
			"Location", filters.localizacao, ["lft", "rgt", "custom_empresa"], as_dict=True
		)
		if not location:
			frappe.throw(_("Localização {0} não encontrada.").format(filters.localizacao))
		if filters.empresa and location.custom_empresa != filters.empresa:
			frappe.throw(
				_("A localização {0} não está vinculada à empresa {1}.").format(
					filters.localizacao, filters.empresa
				)
			)
		params.update(lft=location.lft, rgt=location.rgt)

	query = ASSETS_SQL_V16 if frappe.get_meta("Asset").has_field("net_purchase_amount") else ASSETS_SQL
	assets = frappe.db.sql(query, params, as_dict=True)
	for row in assets:
		row.custodiante = row.nome_custodiante or row.custodiante
	return assets


def asset_columns():
	return [
		{"label": _("Controle BHCL"), "fieldname": "controle_bhcl", "fieldtype": "Data", "width": 110},
		{
			"label": _("Patrimônio Prefeitura"),
			"fieldname": "patrimonio_prefeitura",
			"fieldtype": "Data",
			"width": 130,
		},
		{
			"label": _("Categoria"),
			"fieldname": "categoria",
			"fieldtype": "Link",
			"options": "Asset Category",
			"width": 160,
		},
		{"label": _("Utilização"), "fieldname": "utilizacao", "fieldtype": "Data", "width": 110},
		{"label": _("Estado de conservação"), "fieldname": "conservacao", "fieldtype": "Data", "width": 120},
		{"label": _("Situação"), "fieldname": "status", "fieldtype": "Data", "width": 130},
		{"label": _("Custodiante"), "fieldname": "custodiante", "fieldtype": "Data", "width": 180},
		{"label": _("Data de aquisição"), "fieldname": "data_aquisicao", "fieldtype": "Date", "width": 110},
		{
			"label": _("Valor de aquisição"),
			"fieldname": "valor_aquisicao",
			"fieldtype": "Currency",
			"width": 130,
		},
		{"label": _("Valor contábil"), "fieldname": "valor_contabil", "fieldtype": "Currency", "width": 130},
	]


def build_summary(assets, extra=None):
	return [
		{"label": _("Ativos"), "value": len(assets), "datatype": "Int", "indicator": "Blue"},
		*(extra or []),
		{
			"label": _("Valor de aquisição"),
			"value": sum(r.valor_aquisicao or 0 for r in assets),
			"datatype": "Currency",
			"indicator": "Green",
		},
		{
			"label": _("Valor contábil"),
			"value": sum(r.valor_contabil or 0 for r in assets),
			"datatype": "Currency",
			"indicator": "Green",
		},
	]
