// Copyright (c) 2024, Your Company and contributors
// For license information, please see license.txt

frappe.ui.form.on("Consultant Performance", {
    refresh: function (frm) {
        // Recalculate button
        frm.add_custom_button(__("Recalculate Metrics"), function () {
            frm.call("calculate_all_metrics").then(() => {
                frm.reload_doc();
                frappe.msgprint(__("Metrics recalculated successfully!"));
            });
        });

        // Performance rating styling
        style_performance_rating(frm);

        // Show performance summary
        show_performance_summary(frm);
    },

    performance_rating: function (frm) {
        style_performance_rating(frm);
    }
});

function style_performance_rating(frm) {
    let rating = frm.doc.performance_rating;
    let colors = {
        "Excellent": "#28a745",
        "Good": "#17a2b8",
        "Needs Improvement": "#dc3545"
    };

    let color = colors[rating] || "#6c757d";

    frm.fields_dict.performance_rating.$wrapper.find("select").css({
        "background-color": color,
        "color": "#fff",
        "font-weight": "bold"
    });
}

function show_performance_summary(frm) {
    if (!frm.doc.consultant) return;

    let sla_color = frm.doc.sla_compliance_rate >= 95 ? "green" :
        frm.doc.sla_compliance_rate >= 85 ? "orange" : "red";

    let html = `
        <div style="display: flex; gap: 20px; flex-wrap: wrap; margin: 15px 0;">
            <div style="flex: 1; min-width: 150px; text-align: center; padding: 15px; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 24px; font-weight: bold; color: #2c3e50;">${frm.doc.active_onboardings || 0}</div>
                <div style="color: #6c757d; font-size: 12px;">Active Onboardings</div>
            </div>
            <div style="flex: 1; min-width: 150px; text-align: center; padding: 15px; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 24px; font-weight: bold; color: #28a745;">${frm.doc.completed_onboardings || 0}</div>
                <div style="color: #6c757d; font-size: 12px;">Completed</div>
            </div>
            <div style="flex: 1; min-width: 150px; text-align: center; padding: 15px; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 24px; font-weight: bold; color: #17a2b8;">${frm.doc.tickets_resolved || 0}</div>
                <div style="color: #6c757d; font-size: 12px;">Tickets Resolved</div>
            </div>
            <div style="flex: 1; min-width: 150px; text-align: center; padding: 15px; background: #f8f9fa; border-radius: 8px;">
                <div style="font-size: 24px; font-weight: bold; color: ${sla_color};">${(frm.doc.sla_compliance_rate || 0).toFixed(1)}%</div>
                <div style="color: #6c757d; font-size: 12px;">SLA Compliance</div>
            </div>
        </div>
    `;

    frm.set_df_property("consultant_section", "description", html);
}
