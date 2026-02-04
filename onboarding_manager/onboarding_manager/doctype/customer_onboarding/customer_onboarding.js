// Copyright (c) 2024, Your Company and contributors
// For license information, please see license.txt

frappe.ui.form.on("Customer Onboarding", {
    refresh: function (frm) {
        // Add health score indicator styling
        update_health_indicator(frm);

        // Add custom buttons
        if (frm.doc.onboarding_stage !== "Go-Live") {
            frm.add_custom_button(__("Advance Stage"), function () {
                advance_stage(frm);
            }, __("Actions"));
        }

        if (frm.doc.onboarding_stage === "Training Complete") {
            frm.add_custom_button(__("Request Go-Live Approval"), function () {
                request_golive_approval(frm);
            }, __("Actions"));
        }

        // Add quick ticket button
        frm.add_custom_button(__("Create Support Ticket"), function () {
            frappe.new_doc("Support Ticket", {
                customer: frm.doc.name
            });
        }, __("Actions"));

        // Show checklist progress
        show_checklist_progress(frm);

        // Show stage timeline
        show_stage_timeline(frm);
    },

    onboarding_stage: function (frm) {
        update_health_indicator(frm);
    },

    customer_health_score: function (frm) {
        update_health_indicator(frm);
    },

    expected_golive_date: function (frm) {
        if (frm.doc.start_date && frm.doc.expected_golive_date) {
            let start = frappe.datetime.str_to_obj(frm.doc.start_date);
            let expected = frappe.datetime.str_to_obj(frm.doc.expected_golive_date);
            let days = frappe.datetime.get_diff(expected, start);

            if (days < 7) {
                frappe.msgprint(__("Warning: Expected timeline is less than 7 days. This may be too aggressive."));
            }
        }
    }
});

frappe.ui.form.on("Onboarding Checklist Item", {
    status: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        if (row.status === "Completed") {
            frappe.model.set_value(cdt, cdn, "completed_date", frappe.datetime.nowdate());
        }

        // Trigger completion percentage recalculation
        calculate_completion(frm);
    }
});

function update_health_indicator(frm) {
    let score = frm.doc.customer_health_score;
    let color_map = {
        "Green": "#28a745",
        "Yellow": "#ffc107",
        "Red": "#dc3545"
    };

    let color = color_map[score] || "#6c757d";

    // Update the health score field styling
    frm.fields_dict.customer_health_score.$wrapper.find("select").css({
        "background-color": color,
        "color": score === "Yellow" ? "#000" : "#fff",
        "font-weight": "bold"
    });

    // Add indicator to page
    frm.page.set_indicator(score, color);
}

function calculate_completion(frm) {
    let total = frm.doc.onboarding_checklist ? frm.doc.onboarding_checklist.length : 0;
    let completed = 0;

    if (frm.doc.onboarding_checklist) {
        completed = frm.doc.onboarding_checklist.filter(item => item.status === "Completed").length;
    }

    let percent = total > 0 ? (completed / total * 100) : 0;
    frm.set_value("checklist_completion_percent", percent);
}

function show_checklist_progress(frm) {
    let percent = frm.doc.checklist_completion_percent || 0;
    let color = percent >= 80 ? "green" : percent >= 50 ? "orange" : "red";

    let html = `
        <div class="progress" style="height: 25px; margin-bottom: 15px;">
            <div class="progress-bar bg-${color}" role="progressbar" 
                 style="width: ${percent}%;" 
                 aria-valuenow="${percent}" aria-valuemin="0" aria-valuemax="100">
                ${Math.round(percent)}% Complete
            </div>
        </div>
    `;

    frm.set_df_property("checklist_section", "description", html);
}

function show_stage_timeline(frm) {
    if (!frm.doc.stage_history) return;

    try {
        let history = JSON.parse(frm.doc.stage_history);
        let stages = [
            "New Lead",
            "Documents Collected",
            "System Setup",
            "Training Scheduled",
            "Training Complete",
            "Go-Live"
        ];

        let current_idx = stages.indexOf(frm.doc.onboarding_stage);

        let html = '<div class="stage-timeline" style="display: flex; justify-content: space-between; margin: 20px 0;">';

        stages.forEach((stage, idx) => {
            let is_completed = idx < current_idx;
            let is_current = idx === current_idx;
            let color = is_completed ? "#28a745" : is_current ? "#007bff" : "#e9ecef";
            let text_color = (is_completed || is_current) ? "#fff" : "#6c757d";

            html += `
                <div style="text-align: center; flex: 1;">
                    <div style="width: 30px; height: 30px; border-radius: 50%; 
                                background: ${color}; color: ${text_color};
                                display: inline-flex; align-items: center; justify-content: center;
                                font-weight: bold; font-size: 12px;">
                        ${is_completed ? "✓" : idx + 1}
                    </div>
                    <div style="font-size: 10px; margin-top: 5px; color: ${is_current ? "#007bff" : "#6c757d"};">
                        ${stage}
                    </div>
                </div>
            `;
        });

        html += '</div>';

        frm.set_df_property("customer_section", "description", html);
    } catch (e) {
        console.log("Error parsing stage history:", e);
    }
}

function advance_stage(frm) {
    let stages = [
        "New Lead",
        "Documents Collected",
        "System Setup",
        "Training Scheduled",
        "Training Complete",
        "Go-Live"
    ];

    let current_idx = stages.indexOf(frm.doc.onboarding_stage);

    if (current_idx < stages.length - 1) {
        let next_stage = stages[current_idx + 1];

        if (next_stage === "Go-Live") {
            frappe.msgprint(__("Go-Live requires manager approval. Please use 'Request Go-Live Approval' button."));
            return;
        }

        frappe.confirm(
            __("Advance to '{0}' stage?", [next_stage]),
            function () {
                frm.set_value("onboarding_stage", next_stage);
                frm.save();
            }
        );
    }
}

function request_golive_approval(frm) {
    frappe.call({
        method: "frappe.client.get_list",
        args: {
            doctype: "User",
            filters: { "role_profile_name": ["like", "%Manager%"] },
            fields: ["name", "full_name"],
            limit_page_length: 0
        },
        callback: function (r) {
            if (r.message && r.message.length > 0) {
                frappe.msgprint({
                    title: __("Go-Live Approval Requested"),
                    message: __("An approval request has been sent to the management team."),
                    indicator: "green"
                });

                // In real implementation, this would create a workflow action
                frappe.call({
                    method: "frappe.core.doctype.communication.email.make",
                    args: {
                        recipients: r.message.map(u => u.name).join(","),
                        subject: `Go-Live Approval Request: ${frm.doc.customer_company}`,
                        content: `Please review and approve Go-Live for ${frm.doc.customer_company}. 
                                  Health Score: ${frm.doc.customer_health_score}
                                  Checklist Completion: ${frm.doc.checklist_completion_percent}%`
                    }
                });
            }
        }
    });
}
