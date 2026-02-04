# Copyright (c) 2024, Your Company
# For license information, please see license.txt

"""
Mock Data Generator for Onboarding Manager

Generates realistic test data for demonstration:
- 30 Customer Onboarding records with varied stages
- 50 Support Tickets with priority/status distribution
- 5 Consultant Performance records

Run with: bench --site [sitename] execute onboarding_manager.commands.generate_mock_data.run
"""

import frappe
from frappe.utils import nowdate, add_days, getdate, random_string
from datetime import datetime, timedelta
import random
import json

# Try to import Faker, fall back to basic random if not available
try:
    from faker import Faker
    fake = Faker()
    HAS_FAKER = True
except ImportError:
    HAS_FAKER = False


# Company data
COMPANY_PREFIXES = ["Tech", "Cloud", "Data", "Smart", "Next", "Pro", "Prime", "Alpha", "Beta", "Zeta"]
COMPANY_SUFFIXES = ["Solutions", "Systems", "Labs", "Corp", "Inc", "Technologies", "Digital", "Software", "Analytics", "AI"]
INDUSTRIES = ["SaaS", "E-commerce", "Healthcare", "Finance", "Manufacturing"]
SIZES = ["Startup", "SMB", "Enterprise"]

# Consultant names
CONSULTANTS = [
    {"first": "Sarah", "last": "Johnson", "email": "sarah.johnson@company.com"},
    {"first": "Michael", "last": "Chen", "email": "michael.chen@company.com"},
    {"first": "Emily", "last": "Rodriguez", "email": "emily.rodriguez@company.com"},
    {"first": "David", "last": "Patel", "email": "david.patel@company.com"},
    {"first": "Jennifer", "last": "Williams", "email": "jennifer.williams@company.com"},
]

# Support ticket templates
TICKET_TEMPLATES = {
    "Technical": [
        "Unable to configure SSO integration with Azure AD",
        "Dashboard not loading for mobile users on iOS",
        "API rate limiting errors during peak hours",
        "Custom report export failing with timeout error",
        "Webhook notifications not being delivered",
        "User permissions not syncing correctly",
        "Search functionality returning incorrect results",
        "PDF generation hanging on large documents",
    ],
    "Billing": [
        "Billing discrepancy in last month's invoice",
        "Need to update payment method to corporate card",
        "Question about enterprise pricing tier",
        "Requesting invoice for Q4 expenses",
        "Subscription renewal date clarification needed",
    ],
    "Training": [
        "Training session recording access needed",
        "Request for additional admin training session",
        "Need documentation for new features",
        "Onboarding training for new team members",
        "Video tutorial request for advanced workflows",
    ],
    "Feature Request": [
        "Request for custom field in CRM module",
        "Need bulk import functionality for contacts",
        "Dark mode support for the dashboard",
        "Integration with Slack for notifications",
        "Mobile app push notifications feature",
    ],
}

# Checklist templates
DEFAULT_CHECKLIST = [
    {"task": "Initial kickoff call", "stage": "New Lead"},
    {"task": "Requirements gathering", "stage": "New Lead"},
    {"task": "Collect business documents", "stage": "Documents Collected"},
    {"task": "Review and validate documents", "stage": "Documents Collected"},
    {"task": "Create customer account", "stage": "System Setup"},
    {"task": "Configure user permissions", "stage": "System Setup"},
    {"task": "Set up integrations", "stage": "System Setup"},
    {"task": "Import historical data", "stage": "System Setup"},
    {"task": "Schedule training sessions", "stage": "Training Scheduled"},
    {"task": "Conduct admin training", "stage": "Training Complete"},
    {"task": "Conduct end-user training", "stage": "Training Complete"},
    {"task": "User acceptance testing", "stage": "Training Complete"},
    {"task": "Final sign-off", "stage": "Go-Live"},
]


def generate_company_name():
    """Generate a realistic company name"""
    if HAS_FAKER:
        return fake.company()
    return f"{random.choice(COMPANY_PREFIXES)}{random.choice(COMPANY_SUFFIXES)} {random.choice(['Inc', 'LLC', 'Corp'])}"


def generate_person_name():
    """Generate a realistic person name"""
    if HAS_FAKER:
        return fake.name()
    first = random.choice(["John", "Jane", "Mike", "Sarah", "David", "Emily"])
    last = random.choice(["Smith", "Johnson", "Brown", "Davis", "Wilson"])
    return f"{first} {last}"


def generate_email(name, company):
    """Generate email from name and company"""
    if HAS_FAKER:
        return fake.email()
    first = name.split()[0].lower()
    company_clean = company.split()[0].lower()
    return f"{first}@{company_clean}.com"


def create_consultants():
    """Create consultant users if they don't exist"""
    created = []
    
    for consultant in CONSULTANTS:
        email = consultant["email"]
        
        if frappe.db.exists("User", email):
            created.append(email)
            continue
        
        try:
            user = frappe.get_doc({
                "doctype": "User",
                "email": email,
                "first_name": consultant["first"],
                "last_name": consultant["last"],
                "enabled": 1,
                "user_type": "System User",
                "send_welcome_email": 0
            })
            user.insert(ignore_permissions=True)
            
            # Add role
            user.add_roles("Onboarding Consultant")
            
            created.append(email)
            frappe.db.commit()
        except Exception as e:
            print(f"Error creating user {email}: {e}")
    
    return created


def create_customers(count=30):
    """Create Customer records in ERPNext"""
    created = []
    
    for i in range(count):
        company_name = generate_company_name()
        
        # Check if already exists
        if frappe.db.exists("Customer", company_name):
            company_name = f"{company_name} {random.randint(100, 999)}"
        
        try:
            customer = frappe.get_doc({
                "doctype": "Customer",
                "customer_name": company_name,
                "customer_type": "Company",
                "customer_group": "Commercial",
                "territory": "All Territories"
            })
            customer.insert(ignore_permissions=True)
            created.append(customer.name)
            frappe.db.commit()
        except Exception as e:
            print(f"Error creating customer {company_name}: {e}")
    
    return created


def create_onboardings(customers, consultants):
    """Create Customer Onboarding records with specified distribution"""
    # Stage distribution: 5 New Lead, 7 Documents, 6 Setup, 4 Training Scheduled, 3 Training Complete, 5 Go-Live
    stage_counts = {
        "New Lead": 5,
        "Documents Collected": 7,
        "System Setup": 6,
        "Training Scheduled": 4,
        "Training Complete": 3,
        "Go-Live": 5
    }
    
    stages = ["New Lead", "Documents Collected", "System Setup", "Training Scheduled", "Training Complete", "Go-Live"]
    created = []
    customer_idx = 0
    
    for stage, count in stage_counts.items():
        for _ in range(count):
            if customer_idx >= len(customers):
                break
            
            customer = customers[customer_idx]
            consultant = random.choice(consultants)
            
            # Calculate dates based on stage
            stage_idx = stages.index(stage)
            days_ago = random.randint(3, 30)
            start_date = add_days(nowdate(), -days_ago - (stage_idx * 3))
            expected_golive = add_days(start_date, 14)
            
            # Health score based on delays
            if stage == "Go-Live":
                health = "Green"
                actual_golive = add_days(start_date, random.randint(10, 18))
            elif stage == "Documents Collected":
                # Bottleneck stage - more yellows/reds
                health = random.choices(["Green", "Yellow", "Red"], weights=[30, 50, 20])[0]
                actual_golive = None
            else:
                health = random.choices(["Green", "Yellow", "Red"], weights=[60, 30, 10])[0]
                actual_golive = None
            
            # Generate checklist based on stage
            checklist_items = []
            for item in DEFAULT_CHECKLIST:
                item_stage_idx = stages.index(item["stage"]) if item["stage"] in stages else 0
                
                if item_stage_idx < stage_idx:
                    status = "Completed"
                elif item_stage_idx == stage_idx:
                    status = random.choice(["In Progress", "Completed", "Pending"])
                else:
                    status = "Pending"
                
                checklist_items.append({
                    "task_name": item["task"],
                    "responsible_person": consultant,
                    "status": status,
                    "due_date": add_days(start_date, item_stage_idx * 2 + random.randint(1, 3))
                })
            
            try:
                onboarding = frappe.get_doc({
                    "doctype": "Customer Onboarding",
                    "customer_name": customer,
                    "assigned_consultant": consultant,
                    "onboarding_stage": stage,
                    "start_date": start_date,
                    "expected_golive_date": expected_golive,
                    "actual_golive_date": actual_golive,
                    "customer_health_score": health,
                    "current_blockers": "Waiting for IT team approval" if health == "Red" else "",
                    "onboarding_checklist": checklist_items
                })
                onboarding.insert(ignore_permissions=True)
                created.append(onboarding.name)
                frappe.db.commit()
            except Exception as e:
                print(f"Error creating onboarding for {customer}: {e}")
            
            customer_idx += 1
    
    return created


def create_tickets(onboardings, consultants, count=50):
    """Create Support Tickets with specified distribution"""
    # Status distribution: 15 Open, 10 In Progress, 8 Waiting, 12 Resolved, 5 Closed
    status_dist = {
        "Open": 15,
        "In Progress": 10,
        "Waiting on Customer": 8,
        "Resolved": 12,
        "Closed": 5
    }
    
    # Priority distribution: 5 Critical, 15 High, 20 Medium, 10 Low
    priority_weights = {"Critical": 5, "High": 15, "Medium": 20, "Low": 10}
    priorities = list(priority_weights.keys())
    weights = list(priority_weights.values())
    
    created = []
    
    for status, count_per_status in status_dist.items():
        for _ in range(count_per_status):
            onboarding = random.choice(onboardings) if onboardings else None
            consultant = random.choice(consultants)
            priority = random.choices(priorities, weights=weights)[0]
            issue_type = random.choice(list(TICKET_TEMPLATES.keys()))
            description = random.choice(TICKET_TEMPLATES[issue_type])
            
            # Calculate times
            created_hours_ago = random.randint(1, 72)
            created_on = add_days(nowdate(), 0)  # Will add time component
            
            # SLA breach for some critical tickets
            sla_breached = priority == "Critical" and status in ["Open", "In Progress"] and random.random() > 0.5
            
            try:
                ticket = frappe.get_doc({
                    "doctype": "Support Ticket",
                    "customer": onboarding,
                    "issue_type": issue_type,
                    "priority": priority,
                    "status": status,
                    "assigned_to": consultant,
                    "description": f"<p>{description}</p><p>Customer reported this issue and needs assistance.</p>",
                    "sla_response_breached": 1 if sla_breached else 0,
                    "sla_resolution_breached": 1 if sla_breached else 0,
                    "resolution_notes": f"<p>Issue resolved by {consultant}</p>" if status in ["Resolved", "Closed"] else "",
                    "customer_rating": random.randint(3, 5) if status == "Closed" else 0
                })
                ticket.insert(ignore_permissions=True)
                created.append(ticket.name)
                frappe.db.commit()
            except Exception as e:
                print(f"Error creating ticket: {e}")
    
    return created


def create_performance_records(consultants):
    """Create Consultant Performance records"""
    from frappe.utils import get_first_day
    
    current_month = get_first_day(nowdate())
    created = []
    
    for consultant in consultants:
        try:
            perf = frappe.get_doc({
                "doctype": "Consultant Performance",
                "consultant": consultant,
                "month": current_month
            })
            perf.insert(ignore_permissions=True)
            created.append(perf.name)
            frappe.db.commit()
        except Exception as e:
            print(f"Error creating performance record for {consultant}: {e}")
    
    return created


def run():
    """Main function to generate all mock data"""
    print("=" * 60)
    print("Onboarding Manager - Mock Data Generator")
    print("=" * 60)
    
    # Create consultants
    print("\n1. Creating consultants...")
    consultants = create_consultants()
    print(f"   Created/found {len(consultants)} consultants")
    
    # Create customers
    print("\n2. Creating customers...")
    customers = create_customers(30)
    print(f"   Created {len(customers)} customers")
    
    # Create onboardings
    print("\n3. Creating onboarding records...")
    onboardings = create_onboardings(customers, consultants)
    print(f"   Created {len(onboardings)} onboarding records")
    
    # Create support tickets
    print("\n4. Creating support tickets...")
    tickets = create_tickets(onboardings, consultants, 50)
    print(f"   Created {len(tickets)} support tickets")
    
    # Create performance records
    print("\n5. Creating performance records...")
    performance = create_performance_records(consultants)
    print(f"   Created {len(performance)} performance records")
    
    print("\n" + "=" * 60)
    print("Mock data generation complete!")
    print("=" * 60)
    
    return {
        "consultants": len(consultants),
        "customers": len(customers),
        "onboardings": len(onboardings),
        "tickets": len(tickets),
        "performance_records": len(performance)
    }
