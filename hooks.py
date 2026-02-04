app_name = "onboarding_manager"
app_title = "Onboarding Manager"
app_publisher = "Your Company"
app_description = "Customer Onboarding and Support Management for SaaS Companies"
app_email = "support@yourcompany.com"
app_license = "MIT"

# Includes in <head>
# ------------------
app_include_css = "/assets/onboarding_manager/css/onboarding_manager.css"
app_include_js = "/assets/onboarding_manager/js/onboarding_manager.js"

# Document Events
# ---------------
doc_events = {
    "Customer Onboarding": {
        "validate": "onboarding_manager.onboarding_manager.doctype.customer_onboarding.customer_onboarding.validate_onboarding",
        "on_update": "onboarding_manager.onboarding_manager.doctype.customer_onboarding.customer_onboarding.on_update_onboarding",
        "before_insert": "onboarding_manager.onboarding_manager.doctype.customer_onboarding.customer_onboarding.before_insert_onboarding",
    },
    "Support Ticket": {
        "validate": "onboarding_manager.onboarding_manager.doctype.support_ticket.support_ticket.validate_ticket",
        "on_update": "onboarding_manager.onboarding_manager.doctype.support_ticket.support_ticket.on_update_ticket",
        "before_insert": "onboarding_manager.onboarding_manager.doctype.support_ticket.support_ticket.before_insert_ticket",
    },
}

# Scheduled Tasks
# ---------------
scheduler_events = {
    "hourly": [
        "onboarding_manager.onboarding_manager.doctype.support_ticket.support_ticket.check_sla_breaches",
    ],
    "daily": [
        "onboarding_manager.onboarding_manager.doctype.customer_onboarding.customer_onboarding.update_health_scores",
    ],
    "weekly": [
        "onboarding_manager.onboarding_manager.doctype.consultant_performance.consultant_performance.calculate_weekly_metrics",
    ],
    "monthly": [
        "onboarding_manager.onboarding_manager.doctype.consultant_performance.consultant_performance.generate_monthly_reports",
    ],
}

# Fixtures
# --------
fixtures = [
    {"dt": "Role", "filters": [["name", "in", ["Onboarding Consultant", "Onboarding Manager"]]]},
]

# Permissions
# -----------
has_permission = {
    "Customer Onboarding": "onboarding_manager.onboarding_manager.doctype.customer_onboarding.customer_onboarding.has_permission",
    "Support Ticket": "onboarding_manager.onboarding_manager.doctype.support_ticket.support_ticket.has_permission",
}

# Website
website_route_rules = [
    {"from_route": "/onboarding/<path:app_path>", "to_route": "onboarding"},
]
