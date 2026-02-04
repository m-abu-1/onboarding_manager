# Copyright (c) 2024, Your Company and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime, time_diff_in_hours, add_to_date, get_datetime
from datetime import timedelta


# SLA Configuration (in hours)
SLA_CONFIG = {
    "Critical": {"response": 2, "resolution": 8},
    "High": {"response": 4, "resolution": 24},
    "Medium": {"response": 8, "resolution": 48},
    "Low": {"response": 24, "resolution": 120},  # 5 days = 120 hours
}


class SupportTicket(Document):
    def validate(self):
        self.calculate_sla_times()
        self.check_sla_breach()
        self.calculate_response_resolution_times()

    def before_insert(self):
        """Initialize ticket on creation"""
        self.created_on = now_datetime()
        self.ticket_id = self.name
        self.set_sla_deadlines()
        
        # Auto-assign to onboarding consultant if linked
        if self.customer and not self.assigned_to:
            onboarding = frappe.get_doc("Customer Onboarding", self.customer)
            if onboarding.assigned_consultant:
                self.assigned_to = onboarding.assigned_consultant

    def on_update(self):
        """Handle status changes"""
        if self.has_value_changed("status"):
            # Set first response time when moving from Open
            if self.get_db_value("status") == "Open" and self.status in ["In Progress", "Waiting on Customer"]:
                if not self.first_response_at:
                    self.db_set("first_response_at", now_datetime())
            
            # Set resolved time
            if self.status == "Resolved" and not self.resolved_at:
                self.db_set("resolved_at", now_datetime())
            
            # Send notification
            self.send_status_notification()

    def set_sla_deadlines(self):
        """Set SLA response and resolution deadlines based on priority"""
        sla = SLA_CONFIG.get(self.priority, SLA_CONFIG["Medium"])
        created = get_datetime(self.created_on) if self.created_on else now_datetime()
        
        self.sla_response_due = add_to_date(created, hours=sla["response"])
        self.sla_resolution_due = add_to_date(created, hours=sla["resolution"])

    def calculate_sla_times(self):
        """Recalculate SLA deadlines if priority changes"""
        if self.has_value_changed("priority"):
            self.set_sla_deadlines()

    def check_sla_breach(self):
        """Check if SLA has been breached"""
        now = now_datetime()
        
        # Response SLA breach
        if self.sla_response_due and not self.first_response_at:
            if now > get_datetime(self.sla_response_due):
                self.sla_response_breached = 1
        elif self.first_response_at and self.sla_response_due:
            if get_datetime(self.first_response_at) > get_datetime(self.sla_response_due):
                self.sla_response_breached = 1
        
        # Resolution SLA breach
        if self.sla_resolution_due and self.status not in ["Resolved", "Closed"]:
            if now > get_datetime(self.sla_resolution_due):
                self.sla_resolution_breached = 1
        elif self.resolved_at and self.sla_resolution_due:
            if get_datetime(self.resolved_at) > get_datetime(self.sla_resolution_due):
                self.sla_resolution_breached = 1

    def calculate_response_resolution_times(self):
        """Calculate actual response and resolution times in hours"""
        if self.first_response_at and self.created_on:
            self.first_response_time_hours = time_diff_in_hours(
                self.first_response_at, self.created_on
            )
        
        if self.resolved_at and self.created_on:
            self.resolution_time_hours = time_diff_in_hours(
                self.resolved_at, self.created_on
            )

    def send_status_notification(self):
        """Send email on status change"""
        subject = f"Support Ticket {self.name}: Status Changed to {self.status}"
        message = f"""
        <p>Your support ticket has been updated.</p>
        <p><strong>Ticket:</strong> {self.name}</p>
        <p><strong>Status:</strong> {self.status}</p>
        <p><strong>Priority:</strong> {self.priority}</p>
        """
        
        if self.assigned_to:
            try:
                frappe.sendmail(
                    recipients=[self.assigned_to],
                    subject=subject,
                    message=message,
                    now=True
                )
            except Exception:
                pass


def validate_ticket(doc, method):
    """Hook for validate event"""
    pass


def on_update_ticket(doc, method):
    """Hook for on_update event"""
    pass


def before_insert_ticket(doc, method):
    """Hook for before_insert event"""
    pass


def check_sla_breaches():
    """Scheduled job to check and alert on impending SLA breaches"""
    now = now_datetime()
    
    # Find tickets at 80% of SLA time (about to breach)
    open_tickets = frappe.get_all(
        "Support Ticket",
        filters={
            "status": ["in", ["Open", "In Progress"]],
            "sla_resolution_breached": 0
        },
        fields=["name", "sla_resolution_due", "assigned_to", "escalated_to", "priority", "customer"]
    )
    
    for ticket in open_tickets:
        if not ticket.sla_resolution_due:
            continue
        
        sla_due = get_datetime(ticket.sla_resolution_due)
        time_remaining = (sla_due - now).total_seconds() / 3600  # hours
        
        sla = SLA_CONFIG.get(ticket.priority, SLA_CONFIG["Medium"])
        threshold = sla["resolution"] * 0.2  # 20% remaining = 80% used
        
        if 0 < time_remaining <= threshold:
            # Escalate ticket
            escalate_ticket(ticket)


def escalate_ticket(ticket):
    """Escalate ticket to manager"""
    # Find a manager
    managers = frappe.get_all(
        "Has Role",
        filters={"role": "Onboarding Manager", "parenttype": "User"},
        fields=["parent"]
    )
    
    if managers:
        manager = managers[0].parent
        
        # Update ticket
        frappe.db.set_value("Support Ticket", ticket.name, "escalated_to", manager)
        
        # Send alert
        frappe.publish_realtime(
            "msgprint",
            f"⚠️ SLA Warning: Ticket {ticket.name} is about to breach! Time remaining: {time_remaining:.1f} hours",
            user=manager
        )
        
        # Send email
        try:
            frappe.sendmail(
                recipients=[manager],
                subject=f"🚨 SLA Alert: {ticket.name} - Escalation Required",
                message=f"""
                <p><strong>Urgent:</strong> Support ticket is about to breach SLA.</p>
                <p><strong>Ticket:</strong> {ticket.name}</p>
                <p><strong>Priority:</strong> {ticket.priority}</p>
                <p><strong>Customer:</strong> {ticket.customer}</p>
                <p><strong>Currently Assigned:</strong> {ticket.assigned_to}</p>
                <p>Please take immediate action.</p>
                """,
                now=True
            )
        except Exception:
            pass


def has_permission(doc, ptype, user):
    """Custom permission check for tickets"""
    if frappe.session.user == "Administrator":
        return True
    
    # Consultants can see tickets assigned to them or their customers
    if "Onboarding Consultant" in frappe.get_roles(user):
        if doc.assigned_to == user:
            return True
        # Check if they own the customer onboarding
        if doc.customer:
            onboarding = frappe.get_doc("Customer Onboarding", doc.customer)
            if onboarding.assigned_consultant == user:
                return True
    
    # Managers can see all
    if "Onboarding Manager" in frappe.get_roles(user):
        return True
    
    return True


@frappe.whitelist()
def get_ticket_metrics():
    """API endpoint for ticket dashboard metrics"""
    total_open = frappe.db.count("Support Ticket", filters={"status": ["in", ["Open", "In Progress"]]})
    total_breached = frappe.db.count("Support Ticket", filters={"sla_resolution_breached": 1})
    
    # Average resolution time
    avg_resolution = frappe.db.sql("""
        SELECT AVG(resolution_time_hours) as avg_hours
        FROM `tabSupport Ticket`
        WHERE status IN ('Resolved', 'Closed')
        AND resolution_time_hours IS NOT NULL
    """, as_dict=True)
    
    # SLA compliance rate
    total_resolved = frappe.db.count("Support Ticket", filters={"status": ["in", ["Resolved", "Closed"]]})
    breached_resolved = frappe.db.count("Support Ticket", filters={
        "status": ["in", ["Resolved", "Closed"]],
        "sla_resolution_breached": 1
    })
    
    compliance_rate = ((total_resolved - breached_resolved) / total_resolved * 100) if total_resolved > 0 else 100
    
    return {
        "total_open": total_open,
        "total_breached": total_breached,
        "avg_resolution_hours": avg_resolution[0].avg_hours if avg_resolution else 0,
        "sla_compliance_rate": round(compliance_rate, 1)
    }


@frappe.whitelist()
def get_tickets_by_priority():
    """Get ticket count by priority"""
    return frappe.db.sql("""
        SELECT priority, status, COUNT(*) as count
        FROM `tabSupport Ticket`
        GROUP BY priority, status
        ORDER BY FIELD(priority, 'Critical', 'High', 'Medium', 'Low')
    """, as_dict=True)


@frappe.whitelist()
def get_tickets_by_type():
    """Get ticket count by issue type"""
    return frappe.db.sql("""
        SELECT issue_type, COUNT(*) as count
        FROM `tabSupport Ticket`
        GROUP BY issue_type
    """, as_dict=True)
