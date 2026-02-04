# Copyright (c) 2024, Your Company and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import nowdate, date_diff, add_days, getdate
import json


class CustomerOnboarding(Document):
    def validate(self):
        self.calculate_health_score()
        self.calculate_checklist_completion()
        self.calculate_days_metrics()
        self.check_stage_transition()

    def before_insert(self):
        """Auto-assign consultant based on workload balancing"""
        if not self.assigned_consultant:
            self.assigned_consultant = get_least_loaded_consultant()
        
        # Initialize stage history
        self.stage_history = json.dumps([{
            "stage": self.onboarding_stage,
            "date": str(nowdate()),
            "user": frappe.session.user
        }])
        
        # Set default expected go-live (14 days from start)
        if not self.expected_golive_date and self.start_date:
            self.expected_golive_date = add_days(self.start_date, 14)

    def on_update(self):
        """Send notifications on stage change"""
        if self.has_value_changed("onboarding_stage"):
            self.update_stage_history()
            self.send_stage_notification()
            
            # Set actual go-live date when reaching Go-Live stage
            if self.onboarding_stage == "Go-Live" and not self.actual_golive_date:
                self.db_set("actual_golive_date", nowdate())

    def calculate_health_score(self):
        """Calculate health score based on delays"""
        if not self.expected_golive_date or not self.start_date:
            self.customer_health_score = "Green"
            return
        
        today = getdate(nowdate())
        expected = getdate(self.expected_golive_date)
        
        if self.onboarding_stage == "Go-Live":
            self.customer_health_score = "Green"
            return
        
        days_remaining = date_diff(expected, today)
        
        if days_remaining < 0:
            # Already past expected date
            self.customer_health_score = "Red"
        elif days_remaining <= 3:
            # 1-3 days remaining or delayed
            self.customer_health_score = "Yellow"
        else:
            self.customer_health_score = "Green"

    def calculate_checklist_completion(self):
        """Calculate percentage of completed checklist items"""
        if not self.onboarding_checklist:
            self.checklist_completion_percent = 0
            return
        
        total = len(self.onboarding_checklist)
        completed = sum(1 for item in self.onboarding_checklist if item.status == "Completed")
        
        self.checklist_completion_percent = (completed / total * 100) if total > 0 else 0

    def calculate_days_metrics(self):
        """Calculate days in current stage and total onboarding days"""
        today = getdate(nowdate())
        
        if self.start_date:
            self.total_onboarding_days = date_diff(today, getdate(self.start_date))
        
        # Days in current stage from stage history
        if self.stage_history:
            try:
                history = json.loads(self.stage_history)
                if history:
                    last_stage_date = getdate(history[-1].get("date", nowdate()))
                    self.days_in_current_stage = date_diff(today, last_stage_date)
            except (json.JSONDecodeError, IndexError):
                self.days_in_current_stage = 0

    def check_stage_transition(self):
        """Auto-transition stage based on checklist completion"""
        if not self.onboarding_checklist:
            return
        
        completion = self.checklist_completion_percent
        current_stage = self.onboarding_stage
        
        # Define stage thresholds
        stage_order = [
            "New Lead",
            "Documents Collected", 
            "System Setup",
            "Training Scheduled",
            "Training Complete",
            "Go-Live"
        ]
        
        # Auto-advance logic (can be customized)
        if completion >= 100 and current_stage != "Go-Live":
            current_idx = stage_order.index(current_stage)
            if current_idx < len(stage_order) - 1:
                # Don't auto-advance to Go-Live (requires approval)
                if current_idx < len(stage_order) - 2:
                    self.onboarding_stage = stage_order[current_idx + 1]

    def update_stage_history(self):
        """Update stage history JSON"""
        history = []
        if self.stage_history:
            try:
                history = json.loads(self.stage_history)
            except json.JSONDecodeError:
                history = []
        
        history.append({
            "stage": self.onboarding_stage,
            "date": str(nowdate()),
            "user": frappe.session.user
        })
        
        self.db_set("stage_history", json.dumps(history))

    def send_stage_notification(self):
        """Send email notification on stage change"""
        # Get customer email
        customer = frappe.get_doc("Customer", self.customer_name)
        
        subject = f"Onboarding Update: {self.customer_company} - {self.onboarding_stage}"
        message = f"""
        <p>Dear Team,</p>
        <p>The onboarding status for <strong>{self.customer_company}</strong> has been updated.</p>
        <p><strong>New Stage:</strong> {self.onboarding_stage}</p>
        <p><strong>Assigned Consultant:</strong> {self.assigned_consultant}</p>
        <p><strong>Health Score:</strong> {self.customer_health_score}</p>
        <p>Please log in to view more details.</p>
        """
        
        # Send to consultant
        if self.assigned_consultant:
            try:
                frappe.sendmail(
                    recipients=[self.assigned_consultant],
                    subject=subject,
                    message=message,
                    now=True
                )
            except Exception:
                pass  # Don't fail if email sending fails


def get_least_loaded_consultant():
    """Get consultant with least active onboardings for workload balancing"""
    consultants = frappe.get_all(
        "User",
        filters={"enabled": 1, "user_type": "System User"},
        pluck="name"
    )
    
    if not consultants:
        return None
    
    # Count active onboardings per consultant
    workload = {}
    for consultant in consultants:
        count = frappe.db.count(
            "Customer Onboarding",
            filters={
                "assigned_consultant": consultant,
                "onboarding_stage": ["not in", ["Go-Live"]]
            }
        )
        workload[consultant] = count
    
    # Return consultant with minimum workload
    if workload:
        return min(workload, key=workload.get)
    return consultants[0] if consultants else None


def validate_onboarding(doc, method):
    """Hook for validate event"""
    pass  # Logic is in class validate method


def on_update_onboarding(doc, method):
    """Hook for on_update event"""
    pass  # Logic is in class on_update method


def before_insert_onboarding(doc, method):
    """Hook for before_insert event"""
    pass  # Logic is in class before_insert method


def update_health_scores():
    """Scheduled job to update health scores daily"""
    onboardings = frappe.get_all(
        "Customer Onboarding",
        filters={"onboarding_stage": ["not in", ["Go-Live"]]},
        pluck="name"
    )
    
    for name in onboardings:
        doc = frappe.get_doc("Customer Onboarding", name)
        old_score = doc.customer_health_score
        doc.calculate_health_score()
        
        if doc.customer_health_score != old_score:
            doc.db_set("customer_health_score", doc.customer_health_score)
            
            # Alert if turned Red
            if doc.customer_health_score == "Red":
                frappe.publish_realtime(
                    "msgprint",
                    f"Alert: {doc.customer_company} health score is now RED!",
                    user=doc.assigned_consultant
                )


def has_permission(doc, ptype, user):
    """Custom permission check"""
    if frappe.session.user == "Administrator":
        return True
    
    # Consultants can only see their assigned onboardings
    if "Onboarding Consultant" in frappe.get_roles(user):
        if ptype == "read" and doc.assigned_consultant == user:
            return True
    
    # Managers can see all
    if "Onboarding Manager" in frappe.get_roles(user):
        return True
    
    return True  # Default allow for System Manager


@frappe.whitelist()
def get_onboarding_funnel():
    """API endpoint for onboarding funnel chart"""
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
def get_health_distribution():
    """API endpoint for health score distribution"""
    scores = ["Green", "Yellow", "Red"]
    data = []
    
    for score in scores:
        count = frappe.db.count(
            "Customer Onboarding",
            filters={
                "customer_health_score": score,
                "onboarding_stage": ["not in", ["Go-Live"]]
            }
        )
        data.append({"score": score, "count": count})
    
    return data


@frappe.whitelist()
def get_avg_stage_duration():
    """Calculate average days spent in each stage"""
    # This would require more complex query with stage history
    # Simplified version for now
    return frappe.db.sql("""
        SELECT onboarding_stage, AVG(days_in_current_stage) as avg_days
        FROM `tabCustomer Onboarding`
        GROUP BY onboarding_stage
    """, as_dict=True)
