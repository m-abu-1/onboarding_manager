// Copyright (c) 2024, Your Company and contributors
// For license information, please see license.txt

frappe.ui.form.on("Support Ticket", {
    refresh: function (frm) {
        // Update SLA indicators
        update_sla_display(frm);

        // Add action buttons based on status
        if (frm.doc.status === "Open") {
            frm.add_custom_button(__("Start Working"), function () {
                frm.set_value("status", "In Progress");
                frm.save();
            }, __("Actions"));
        }

        if (frm.doc.status === "In Progress") {
            frm.add_custom_button(__("Wait on Customer"), function () {
                frm.set_value("status", "Waiting on Customer");
                frm.save();
            }, __("Actions"));

            frm.add_custom_button(__("Mark Resolved"), function () {
                frappe.prompt([
                    {
                        fieldname: "resolution_notes",
                        fieldtype: "Text Editor",
                        label: "Resolution Notes",
                        reqd: 1
                    }
                ], function (values) {
                    frm.set_value("resolution_notes", values.resolution_notes);
                    frm.set_value("status", "Resolved");
                    frm.save();
                }, __("Resolve Ticket"), __("Submit"));
            }, __("Actions"));
        }

        if (frm.doc.status === "Waiting on Customer") {
            frm.add_custom_button(__("Customer Responded"), function () {
                frm.set_value("status", "In Progress");
                frm.save();
            }, __("Actions"));
        }

        if (frm.doc.status === "Resolved") {
            frm.add_custom_button(__("Close Ticket"), function () {
                frm.set_value("status", "Closed");
                frm.save();
            }, __("Actions"));

            frm.add_custom_button(__("Reopen"), function () {
                frm.set_value("status", "In Progress");
                frm.set_value("resolved_at", null);
                frm.save();
            }, __("Actions"));
        }

        // Priority styling
        update_priority_style(frm);

        // Show SLA timer
        if (frm.doc.status !== "Closed" && frm.doc.status !== "Resolved") {
            show_sla_timer(frm);
        }
    },

    priority: function (frm) {
        update_priority_style(frm);

        // Recalculate SLA when priority changes
        if (!frm.is_new()) {
            frappe.msgprint(__("SLA deadlines will be recalculated based on new priority."));
        }
    },

    status: function (frm) {
        update_sla_display(frm);
    }
});

function update_priority_style(frm) {
    let priority = frm.doc.priority;
    let colors = {
        "Critical": "#dc3545",
        "High": "#fd7e14",
        "Medium": "#ffc107",
        "Low": "#28a745"
    };

    let color = colors[priority] || "#6c757d";
    let text_color = priority === "Medium" ? "#000" : "#fff";

    frm.fields_dict.priority.$wrapper.find("select").css({
        "background-color": color,
        "color": text_color,
        "font-weight": "bold"
    });

    // Set page indicator
    frm.page.set_indicator(priority, color);
}

function update_sla_display(frm) {
    let html = "";

    if (frm.doc.sla_response_breached) {
        html += '<span class="indicator-pill red">Response SLA Breached</span> ';
    }

    if (frm.doc.sla_resolution_breached) {
        html += '<span class="indicator-pill red">Resolution SLA Breached</span> ';
    }

    if (!frm.doc.sla_response_breached && !frm.doc.sla_resolution_breached) {
        if (frm.doc.status === "Resolved" || frm.doc.status === "Closed") {
            html = '<span class="indicator-pill green">SLA Met</span>';
        } else {
            html = '<span class="indicator-pill blue">Within SLA</span>';
        }
    }

    frm.set_df_property("sla_section", "description", html);
}

function show_sla_timer(frm) {
    if (!frm.doc.sla_resolution_due) return;

    let due = frappe.datetime.str_to_obj(frm.doc.sla_resolution_due);
    let now = new Date();
    let diff = due - now;

    if (diff < 0) {
        frm.dashboard.set_headline(
            `<span style="color: red; font-weight: bold;">
                ⚠️ SLA BREACHED - Overdue by ${format_time_diff(Math.abs(diff))}
            </span>`
        );
    } else {
        let urgency = diff < (2 * 60 * 60 * 1000) ? "color: orange;" : ""; // 2 hours
        frm.dashboard.set_headline(
            `<span style="${urgency}">
                ⏱️ Time to resolution: ${format_time_diff(diff)}
            </span>`
        );
    }
}

function format_time_diff(ms) {
    let hours = Math.floor(ms / (1000 * 60 * 60));
    let minutes = Math.floor((ms % (1000 * 60 * 60)) / (1000 * 60));

    if (hours > 24) {
        let days = Math.floor(hours / 24);
        hours = hours % 24;
        return `${days}d ${hours}h ${minutes}m`;
    }

    return `${hours}h ${minutes}m`;
}
