// Onboarding Manager - Global JavaScript

// Extend frappe.ui with custom utilities
frappe.provide("onboarding_manager");

onboarding_manager = {
    // Format health score with color
    format_health_score: function (score) {
        const colors = {
            "Green": "#28a745",
            "Yellow": "#ffc107",
            "Red": "#dc3545"
        };
        const color = colors[score] || "#6c757d";
        const text_color = score === "Yellow" ? "#000" : "#fff";
        return `<span style="background:${color}; color:${text_color}; padding:2px 8px; border-radius:4px; font-weight:bold;">${score}</span>`;
    },

    // Format priority with color
    format_priority: function (priority) {
        const colors = {
            "Critical": "#dc3545",
            "High": "#fd7e14",
            "Medium": "#ffc107",
            "Low": "#28a745"
        };
        const color = colors[priority] || "#6c757d";
        const text_color = priority === "Medium" ? "#000" : "#fff";
        return `<span style="background:${color}; color:${text_color}; padding:2px 8px; border-radius:4px;">${priority}</span>`;
    },

    // Format time remaining
    format_time_remaining: function (target_datetime) {
        if (!target_datetime) return "";

        const target = new Date(target_datetime);
        const now = new Date();
        const diff = target - now;

        if (diff < 0) {
            return `<span class="sla-timer danger">Overdue by ${this.format_duration(Math.abs(diff))}</span>`;
        } else if (diff < 2 * 60 * 60 * 1000) { // 2 hours
            return `<span class="sla-timer warning">${this.format_duration(diff)} remaining</span>`;
        } else {
            return `<span class="sla-timer success">${this.format_duration(diff)} remaining</span>`;
        }
    },

    // Format duration in hours/minutes
    format_duration: function (ms) {
        const hours = Math.floor(ms / (1000 * 60 * 60));
        const minutes = Math.floor((ms % (1000 * 60 * 60)) / (1000 * 60));

        if (hours > 24) {
            const days = Math.floor(hours / 24);
            const rem_hours = hours % 24;
            return `${days}d ${rem_hours}h`;
        }

        return `${hours}h ${minutes}m`;
    },

    // Show executive summary
    show_executive_summary: function () {
        frappe.call({
            method: "onboarding_manager.api.dashboard_data.get_executive_summary",
            callback: function (r) {
                if (r.message) {
                    const data = r.message;
                    frappe.msgprint({
                        title: __("Executive Summary"),
                        indicator: "blue",
                        message: `
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="onboarding-kpi-card">
                                        <div class="kpi-value">${data.active_onboardings}</div>
                                        <div class="kpi-label">Active Onboardings</div>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="onboarding-kpi-card ${data.avg_onboarding_days <= data.avg_onboarding_target ? 'success' : 'warning'}">
                                        <div class="kpi-value">${data.avg_onboarding_days} days</div>
                                        <div class="kpi-label">Avg Onboarding (Target: ${data.avg_onboarding_target})</div>
                                    </div>
                                </div>
                            </div>
                            <div class="row">
                                <div class="col-md-6">
                                    <div class="onboarding-kpi-card">
                                        <div class="kpi-value">${data.tickets_resolved_month}</div>
                                        <div class="kpi-label">Tickets Resolved (This Month)</div>
                                    </div>
                                </div>
                                <div class="col-md-6">
                                    <div class="onboarding-kpi-card ${data.sla_breach_rate <= data.sla_breach_target ? 'success' : 'danger'}">
                                        <div class="kpi-value">${data.sla_breach_rate}%</div>
                                        <div class="kpi-label">SLA Breach Rate (Target: <${data.sla_breach_target}%)</div>
                                    </div>
                                </div>
                            </div>
                            <div class="row">
                                <div class="col-12">
                                    <div class="onboarding-kpi-card">
                                        <div class="kpi-value">${data.green_customers_percent}%</div>
                                        <div class="kpi-label">Customers On Track (Green Health)</div>
                                        <div style="margin-top:10px;">
                                            <span style="color:#28a745">● Green: ${data.health_distribution.green}</span> |
                                            <span style="color:#ffc107">● Yellow: ${data.health_distribution.yellow}</span> |
                                            <span style="color:#dc3545">● Red: ${data.health_distribution.red}</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        `
                    });
                }
            }
        });
    },

    // Show at-risk customers
    show_at_risk_customers: function () {
        frappe.call({
            method: "onboarding_manager.api.dashboard_data.get_at_risk_customers",
            callback: function (r) {
                if (r.message && r.message.length > 0) {
                    let html = `<table class="table table-bordered">
                        <thead>
                            <tr>
                                <th>Customer</th>
                                <th>Stage</th>
                                <th>Health</th>
                                <th>Days Stuck</th>
                            </tr>
                        </thead>
                        <tbody>`;

                    r.message.forEach(function (row) {
                        const health_badge = onboarding_manager.format_health_score(row.customer_health_score);
                        html += `<tr>
                            <td><a href="/app/customer-onboarding/${row.name}">${row.customer_company}</a></td>
                            <td>${row.onboarding_stage}</td>
                            <td>${health_badge}</td>
                            <td>${row.days_in_current_stage || 0}</td>
                        </tr>`;
                    });

                    html += `</tbody></table>`;

                    frappe.msgprint({
                        title: __("At Risk Customers"),
                        indicator: "orange",
                        message: html
                    });
                } else {
                    frappe.msgprint(__("No at-risk customers found. All customers are on track!"));
                }
            }
        });
    }
};

// Add global shortcuts
$(document).ready(function () {
    // Add keyboard shortcut for executive summary (Ctrl+Shift+E)
    frappe.ui.keys.add_shortcut({
        shortcut: "ctrl+shift+e",
        action: function () {
            onboarding_manager.show_executive_summary();
        },
        description: __("Show Executive Summary")
    });
});
