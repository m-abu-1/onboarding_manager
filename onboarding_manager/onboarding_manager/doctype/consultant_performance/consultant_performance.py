# Copyright (c) 2024, Your Company and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import nowdate, getdate, get_first_day, get_last_day, add_months


class ConsultantPerformance(Document):
    def validate(self):
        self.set_period_dates()
        self.calculate_all_metrics()
        self.determine_performance_rating()

    def set_period_dates(self):
        """Set period start and end dates based on month"""
        if self.month:
            self.period_start = get_first_day(self.month)
            self.period_end = get_last_day(self.month)

    def calculate_all_metrics(self):
        """Calculate all performance metrics"""
        self.calculate_onboarding_metrics()
        self.calculate_ticket_metrics()
        self.calculate_satisfaction_score()

    def calculate_onboarding_metrics(self):
        """Calculate onboarding-related metrics"""
        if not self.consultant or not self.period_start or not self.period_end:
            return
        
        # Active onboardings (not in Go-Live)
        self.active_onboardings = frappe.db.count(
            "Customer Onboarding",
            filters={
                "assigned_consultant": self.consultant,
                "onboarding_stage": ["not in", ["Go-Live"]],
            }
        )
        
        # Completed onboardings in this period
        self.completed_onboardings = frappe.db.count(
            "Customer Onboarding",
            filters={
                "assigned_consultant": self.consultant,
                "onboarding_stage": "Go-Live",
                "actual_golive_date": ["between", [self.period_start, self.period_end]]
            }
        )
        
        # On track vs delayed
        self.onboardings_on_track = frappe.db.count(
            "Customer Onboarding",
            filters={
                "assigned_consultant": self.consultant,
                "onboarding_stage": ["not in", ["Go-Live"]],
                "customer_health_score": "Green"
            }
        )
        
        self.onboardings_delayed = frappe.db.count(
            "Customer Onboarding",
            filters={
                "assigned_consultant": self.consultant,
                "onboarding_stage": ["not in", ["Go-Live"]],
                "customer_health_score": ["in", ["Yellow", "Red"]]
            }
        )
        
        # Average onboarding days for completed ones
        avg_days = frappe.db.sql("""
            SELECT AVG(total_onboarding_days) as avg_days
            FROM `tabCustomer Onboarding`
            WHERE assigned_consultant = %s
            AND onboarding_stage = 'Go-Live'
            AND actual_golive_date BETWEEN %s AND %s
            AND total_onboarding_days > 0
        """, (self.consultant, self.period_start, self.period_end), as_dict=True)
        
        self.average_onboarding_days = avg_days[0].avg_days if avg_days and avg_days[0].avg_days else 0

    def calculate_ticket_metrics(self):
        """Calculate support ticket metrics"""
        if not self.consultant or not self.period_start or not self.period_end:
            return
        
        # Tickets assigned in period
        self.tickets_assigned = frappe.db.count(
            "Support Ticket",
            filters={
                "assigned_to": self.consultant,
                "created_on": ["between", [self.period_start, self.period_end]]
            }
        )
        
        # Tickets resolved in period
        self.tickets_resolved = frappe.db.count(
            "Support Ticket",
            filters={
                "assigned_to": self.consultant,
                "status": ["in", ["Resolved", "Closed"]],
                "resolved_at": ["between", [self.period_start, self.period_end]]
            }
        )
        
        # Average resolution time
        avg_resolution = frappe.db.sql("""
            SELECT AVG(resolution_time_hours) as avg_hours
            FROM `tabSupport Ticket`
            WHERE assigned_to = %s
            AND status IN ('Resolved', 'Closed')
            AND resolved_at BETWEEN %s AND %s
            AND resolution_time_hours IS NOT NULL
        """, (self.consultant, self.period_start, self.period_end), as_dict=True)
        
        self.average_ticket_resolution_hours = avg_resolution[0].avg_hours if avg_resolution and avg_resolution[0].avg_hours else 0
        
        # SLA compliance rate
        total_resolved = self.tickets_resolved
        breached = frappe.db.count(
            "Support Ticket",
            filters={
                "assigned_to": self.consultant,
                "status": ["in", ["Resolved", "Closed"]],
                "resolved_at": ["between", [self.period_start, self.period_end]],
                "sla_resolution_breached": 1
            }
        )
        
        self.sla_compliance_rate = ((total_resolved - breached) / total_resolved * 100) if total_resolved > 0 else 100

    def calculate_satisfaction_score(self):
        """Calculate average customer satisfaction score"""
        if not self.consultant or not self.period_start or not self.period_end:
            return
        
        ratings = frappe.db.sql("""
            SELECT AVG(customer_rating) as avg_rating, COUNT(*) as count
            FROM `tabSupport Ticket`
            WHERE assigned_to = %s
            AND customer_rating > 0
            AND resolved_at BETWEEN %s AND %s
        """, (self.consultant, self.period_start, self.period_end), as_dict=True)
        
        if ratings and ratings[0].avg_rating:
            self.customer_satisfaction_score = ratings[0].avg_rating
            self.total_ratings_received = ratings[0].count
        else:
            self.customer_satisfaction_score = 0
            self.total_ratings_received = 0

    def determine_performance_rating(self):
        """Determine overall performance rating based on metrics"""
        score = 0
        
        # Onboarding efficiency (target: < 14 days average)
        if self.average_onboarding_days > 0:
            if self.average_onboarding_days <= 14:
                score += 30
            elif self.average_onboarding_days <= 21:
                score += 20
            else:
                score += 10
        
        # SLA compliance (target: > 95%)
        if self.sla_compliance_rate >= 95:
            score += 30
        elif self.sla_compliance_rate >= 85:
            score += 20
        else:
            score += 10
        
        # Customer satisfaction (target: > 4.0)
        if self.customer_satisfaction_score >= 4:
            score += 20
        elif self.customer_satisfaction_score >= 3:
            score += 15
        else:
            score += 5
        
        # Health score ratio (on track vs delayed)
        total_active = self.onboardings_on_track + self.onboardings_delayed
        if total_active > 0:
            on_track_ratio = self.onboardings_on_track / total_active
            if on_track_ratio >= 0.8:
                score += 20
            elif on_track_ratio >= 0.6:
                score += 15
            else:
                score += 5
        
        # Determine rating
        if score >= 80:
            self.performance_rating = "Excellent"
        elif score >= 60:
            self.performance_rating = "Good"
        else:
            self.performance_rating = "Needs Improvement"


def calculate_weekly_metrics():
    """Scheduled job to update metrics weekly"""
    today = getdate(nowdate())
    current_month = get_first_day(today)
    
    # Get all consultants
    consultants = frappe.get_all(
        "User",
        filters={"enabled": 1, "user_type": "System User"},
        pluck="name"
    )
    
    for consultant in consultants:
        # Check if record exists for current month
        existing = frappe.db.exists(
            "Consultant Performance",
            {"consultant": consultant, "month": current_month}
        )
        
        if existing:
            doc = frappe.get_doc("Consultant Performance", existing)
            doc.save()
        else:
            # Create new record
            doc = frappe.new_doc("Consultant Performance")
            doc.consultant = consultant
            doc.month = current_month
            doc.insert(ignore_permissions=True)


def generate_monthly_reports():
    """Scheduled job to finalize and send monthly reports"""
    # Get previous month
    today = getdate(nowdate())
    prev_month = get_first_day(add_months(today, -1))
    
    # Get all performance records for previous month
    records = frappe.get_all(
        "Consultant Performance",
        filters={"month": prev_month},
        fields=["name", "consultant", "consultant_name", "performance_rating",
                "completed_onboardings", "tickets_resolved", "sla_compliance_rate"]
    )
    
    if not records:
        return
    
    # Build summary report
    report_html = """
    <h2>Monthly Performance Report</h2>
    <table border="1" cellpadding="5" cellspacing="0">
        <tr>
            <th>Consultant</th>
            <th>Rating</th>
            <th>Onboardings Completed</th>
            <th>Tickets Resolved</th>
            <th>SLA Compliance</th>
        </tr>
    """
    
    for record in records:
        report_html += f"""
        <tr>
            <td>{record.consultant_name or record.consultant}</td>
            <td>{record.performance_rating}</td>
            <td>{record.completed_onboardings}</td>
            <td>{record.tickets_resolved}</td>
            <td>{record.sla_compliance_rate:.1f}%</td>
        </tr>
        """
    
    report_html += "</table>"
    
    # Send to managers
    managers = frappe.get_all(
        "Has Role",
        filters={"role": "Onboarding Manager", "parenttype": "User"},
        fields=["parent"]
    )
    
    if managers:
        try:
            frappe.sendmail(
                recipients=[m.parent for m in managers],
                subject=f"Monthly Performance Report - {prev_month}",
                message=report_html,
                now=True
            )
        except Exception:
            pass


@frappe.whitelist()
def get_consultant_leaderboard():
    """API endpoint for consultant performance leaderboard"""
    current_month = get_first_day(nowdate())
    
    return frappe.get_all(
        "Consultant Performance",
        filters={"month": current_month},
        fields=[
            "consultant", "consultant_name", "performance_rating",
            "completed_onboardings", "tickets_resolved", 
            "customer_satisfaction_score", "sla_compliance_rate"
        ],
        order_by="completed_onboardings desc"
    )
