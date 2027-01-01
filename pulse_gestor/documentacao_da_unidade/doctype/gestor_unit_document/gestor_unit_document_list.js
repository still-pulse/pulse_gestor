// Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
// For license information, please see license.txt

frappe.listview_settings["Gestor Unit Document"] = {
	add_fields: ["status", "possui_validade", "data_fim", "company", "tipo_documento"],
	formatters: {
		// The column is never null: 0 on a document without expiry does not mean "expires today".
		// `value` is empty for a stored 0 (the list passes `doc[field] || ""`), so read the document.
		dias_para_vencimento(value, df, doc) {
			if (!doc.possui_validade || !doc.data_fim) return "";
			// A formatter replaces the whole cell: keep the click-to-filter link and the tooltip.
			const days = doc.dias_para_vencimento;
			return `<span class="ellipsis" title="${__(df.label)}: ${days}">
				<a class="filterable ellipsis" data-filter="${df.fieldname},=,${days}">${days}</a>
			</span>`;
		},
	},
	get_indicator(doc) {
		if (doc.status === "Vencido") {
			return [__("Vencido"), "red", "status,=,Vencido"];
		}
		if (doc.status === "Sem validade") {
			return [__("Sem validade"), "blue", "status,=,Sem validade"];
		}
		return [__("Válido"), "green", "status,=,Válido"];
	},
};
