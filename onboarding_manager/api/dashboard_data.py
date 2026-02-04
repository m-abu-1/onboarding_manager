# Copyright (c) 2024, Your Company and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import nowdate, getdate, get_first_day, add_months


@frappe.whitelist()
def get_executive_summary():
    """
    Get executive summary KPIs for the dashboard.
    Returns:
        - Total active onboardings
        - Average onboarding duration
        - Tickets resolved this month
        - SLA breach rate
        - Customer health distribution
    """
    today = getdate(nowdate())
    month_start = get_first_day(today)
    
    # Total active onboardings
    active_onboardings = frappe.db.count(
        "Customer Onboarding",
        filters={"onboarding_stage": ["not in", ["Go-Live"]]}
    )
    
    # Average onboarding duration (for completed ones)
    avg_duration = frappe.db.sql("""
        SELECT AVG(total_onboarding_days) as avg_days
        FROM `tabCustomer Onboarding`
        WHERE onboarding_stage = 'Go-Live'
        AND total_onboarding_days > 0
    """, as_dict=True)
    avg_onboarding_days = avg_duration[0].avg_days if avg_duration and avg_duration[0].avg_days else 0
    
    # Tickets resolved this month
    tickets_resolved = frappe.db.count(
        "Support Ticket",
        filters={
            "status": ["in", ["Resolved", "Closed"]],
            "resolved_at": [">=", month_start]
        }
    )
    
    # SLA breach rate
    total_tickets = frappe.db.count(
        "Support Ticket",
        filters={"created_on": [">=", month_start]}
    )
    breached_tickets = frappe.db.count(
        "Support Ticket",
        filters={
            "created_on": [">=", month_start],
            "sla_resolution_breached": 1
        }
    )
    sla_breach_rate = (breached_tickets / total_tickets * 100) if total_tickets > 0 else 0
    
    # Health distribution
    green_count = frappe.db.count(
        "Customer Onboarding",
        filters={"customer_health_score": "Green", "onboarding_stage": ["not in", ["Go-Live"]]}
    )
    yellow_count = frappe.db.count(
        "Customer Onboarding", 
        filters={"customer_health_score": "Yellow", "onboarding_stage": ["not in", ["Go-Live"]]}
    )
    red_count = frappe.db.count(
        "Customer Onboarding",
        filters={"customer_health_score": "Red", "onboarding_stage": ["not in", ["Go-Live"]]}
    )
    
    total_active = green_count + yellow_count + red_count
    green_percent = (green_count / total_active * 100) if total_active > 0 else 100
    
    return {
        "active_onboardings": active_onboardings,
        "avg_onboarding_days": round(avg_onboarding_days, 1),
        "avg_onboarding_target": 14,
        "tickets_resolved_month": tickets_resolved,
        "sla_breach_rate": round(sla_breach_rate, 1),
        "sla_breach_target": 5,
        "green_customers_percent": round(green_percent, 1),
        "health_distribution": {
            "green": green_count,
            "yellow": yellow_count,
            "red": red_count
        }
    }


@frappe.whitelist()
def get_onboarding_funnel_data():
    """Get onboarding funnel data for chart"""
    stages = [
        "New Lead",
        "Documents Collected",
        "System Setup",
        "Training Scheduled",
        "Training Complete",
        "Go-Live"
    ]
    
    data = []
    for stage in stages:
        count = frappe.db.count("Customer Onboarding", filters={"onboarding_stage": stage})
        data.append({"stage": stage, "count": count})
    
    return data


@frappe.whitelist()
def get_stage_duration_data():
    """Get average time spent in each stage"""
    return frappe.db.sql("""
        SELECT 
            onboarding_stage as stage,
            AVG(days_in_current_stage) as avg_days,
            COUNT(*) as count
        FROM `tabCustomer Onboarding`
        WHERE onboarding_stage != 'Go-Live'
        GROUP BY onboarding_stage
        ORDER BY FIELD(onboarding_stage, 
            'New Lead', 'Documents Collected', 'System Setup', 
            'Training Scheduled', 'Training Complete')
    """, as_dict=True)


@frappe.whitelist()
def get_monthly_completion_trend():
    """Get monthly onboarding completion trend"""
    return frappe.db.sql("""
        SELECT 
            DATE_FORMAT(actual_golive_date, '%Y-%m') as month,
            COUNT(*) as completions
        FROM `tabCustomer Onboarding`
        WHERE onboarding_stage = 'Go-Live'
        AND actual_golive_date IS NOT NULL
        GROUP BY DATE_FORMAT(actual_golive_date, '%Y-%m')
        ORDER BY month DESC
        LIMIT 12
    """, as_dict=True)


@frappe.whitelist()
def get_ticket_volume_by_priority():
    """Get ticket volume grouped by priority and status"""
    return frappe.db.sql("""
        SELECT 
            priority,
            status,
            COUNT(*) as count
        FROM `tabSupport Ticket`
        GROUP BY priority, status
        ORDER BY FIELD(priority, 'Critical', 'High', 'Medium', 'Low'),
                 FIELD(status, 'Open', 'In Progress', 'Waiting on Customer', 'Resolved', 'Closed')
    """, as_dict=True)


@frappe.whitelist()
def get_resolution_time_trend():
    """Get average resolution time trend by week"""
    return frappe.db.sql("""
        SELECT 
            YEARWEEK(resolved_at) as week,
            AVG(resolution_time_hours) as avg_hours
        FROM `tabSupport Ticket`
        WHERE status IN ('Resolved', 'Closed')
        AND resolved_at IS NOT NULL
        GROUP BY YEARWEEK(resolved_at)
        ORDER BY week DESC
        LIMIT 12
    """, as_dict=True)


@frappe.whitelist()
def get_at_risk_customers():
    """Get customers with Yellow or Red health scores"""
    return frappe.get_all(
        "Customer Onboarding",
        filters={
            "customer_health_score": ["in", ["Yellow", "Red"]],
            "onboarding_stage": ["not in", ["Go-Live"]]
        },
        fields=[
            "name", "customer_company", "assigned_consultant",
            "onboarding_stage", "customer_health_score",
            "days_in_current_stage", "expected_golive_date"
        ],
        order_by="customer_health_score desc, days_in_current_stage desc"
    )


@frappe.whitelist()
def get_sla_breached_tickets():
    """Get tickets that have breached SLA"""
    return frappe.get_all(
        "Support Ticket",
        filters={
            "status": ["not in", ["Resolved", "Closed"]],
            "sla_resolution_breached": 1
        },
        fields=[
            "name", "customer_name_display", "priority",
            "assigned_to", "created_on", "sla_resolution_due"
        ],
        order_by="sla_resolution_due asc"
    )


@frappe.whitelist()
def get_my_active_onboardings(user=None):
    """Get active onboardings for a specific consultant"""
    if not user:
        user = frappe.session.user
    
    return frappe.get_all(
        "Customer Onboarding",
        filters={
            "assigned_consultant": user,
            "onboarding_stage": ["not in", ["Go-Live"]]
        },
        fields=[
            "name", "customer_company", "onboarding_stage",
            "customer_health_score", "expected_golive_date",
            "checklist_completion_percent"
        ],
        order_by="expected_golive_date asc"
    )
