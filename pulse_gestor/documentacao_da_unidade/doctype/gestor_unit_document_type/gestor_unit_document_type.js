// Copyright (c) 2026, StillPulse Tecnologia LTDA and contributors
// For license information, please see license.txt

frappe.ui.form.on("Gestor Unit Document Type", {
	refresh(frm) {
		if (frm.doc.ativo === 0) {
			frm.page.set_indicator(__("Inativo"), "gray");
		}
	},
});
