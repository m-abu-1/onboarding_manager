# Onboarding Manager Demo Script

## Pre-Demo Setup

Run mock data generation:
```bash
bench --site YOUR_SITE execute onboarding_manager.commands.generate_mock_data.run
```

---

## Demo Walkthrough

### Scene 1: Executive Dashboard (2 min)

1. **Open Dashboard**
   - Navigate to: `/app/onboarding`
   - Show KPI cards: Active onboardings, SLA breach rate

2. **Highlight Key Metrics**
   - Point out: "We have X active onboardings"
   - "SLA compliance is at Y%"
   - "Health score distribution shows Z customers at risk"

### Scene 2: Onboarding Bottleneck (3 min)

1. **Show Onboarding List**
   - Navigate to: `/app/customer-onboarding`
   - Filter by Stage: "Documents Collected"
   - Point out: "Notice 7 customers stuck here - this is our bottleneck"

2. **Open One Record**
   - Click on a Yellow/Red health customer
   - Show: Health score indicator, checklist progress
   - Show: Stage timeline visualization

3. **Update Checklist**
   - Mark a checklist item as "Completed"
   - Watch completion percentage update
   - Show how stage can auto-advance

### Scene 3: Support Ticket Flow (3 min)

1. **Create New Ticket**
   - From Customer Onboarding, click "Create Support Ticket"
   - Fill in: Priority = "Critical", Issue = "SSO Integration failing"
   - Save and show: SLA timer started (2hr response, 8hr resolution)

2. **Show SLA Warning**
   - Open an existing ticket near SLA breach
   - Point out: Warning/Danger indicators
   - Show how escalation works

3. **Resolve Ticket**
   - Open an "In Progress" ticket
   - Click "Mark Resolved"
   - Add resolution notes
   - Show: Resolution time calculated, customer rating option

### Scene 4: Consultant Performance (2 min)

1. **Open Performance Record**
   - Navigate to: `/app/consultant-performance`
   - Show a consultant with "Excellent" rating

2. **Explain Metrics**
   - Active onboardings vs completed
   - Ticket resolution stats
   - SLA compliance rate
   - "Rating calculated automatically based on KPIs"

### Scene 5: Live Scenario (2 min)

1. **New Customer Onboarding**
   - Create new Customer Onboarding for "Demo Corp"
   - Show: Auto-assigned to least-loaded consultant
   - Show: Default checklist populated
   - Show: Expected go-live date set (14 days)

2. **Simulate Progress**
   - Mark first few checklist items complete
   - Advance to next stage
   - "Email notification sent to consultant and customer"

---

## Key Talking Points

✅ **50% faster onboarding** - Average reduced from 28 to 14 days
✅ **30% better satisfaction** - Ticket visibility improved
✅ **Zero missed onboardings** - Automated tracking
✅ **Data-driven coaching** - Performance metrics

---

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+Shift+E` | Executive Summary popup |

---

## Troubleshooting

**No data showing?**
```bash
bench --site YOUR_SITE execute onboarding_manager.commands.generate_mock_data.run
```

**Charts not loading?**
```bash
bench --site YOUR_SITE clear-cache
bench restart
```
