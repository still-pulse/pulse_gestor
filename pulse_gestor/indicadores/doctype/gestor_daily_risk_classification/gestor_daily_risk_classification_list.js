frappe.listview_settings["Gestor Daily Risk Classification"] = {
	onload(listview) {
		// This Frappe's SQL validator rejects the accented table name in ORDER BY.
		listview.sort_selector.get_sql_string = function () {
			const fields = new Set([
				"name",
				"creation",
				"modified",
				"idx",
				"unidade",
				"data",
				"protocolo",
				"total_classificados",
				"status",
			]);
			const field = fields.has(this.sort_by) ? this.sort_by : "data";
			const direction = this.sort_order === "asc" ? "asc" : "desc";
			const order_by = `\`${field}\` ${direction}`;
			return ["name", "creation", "modified"].includes(field)
				? order_by
				: `${order_by}, \`name\` ${direction}`;
		};
	},
};
