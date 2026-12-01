from collections import defaultdict
from flask_restful import Resource

from models import Customer, Deal, Followup, Lead, User, VALID_LEAD_STATUSES
from utils import role_required


class AnalyticsDashboardResource(Resource):
    @role_required("Admin", "Sales Employee", "Manager")
    def get(self):
        customers = Customer.query.all()
        leads = Lead.query.all()
        deals = Deal.query.all()
        followups = Followup.query.all()
        employees = User.query.filter(
            User.role.in_(("Sales Employee", "Manager", "Admin"))
        ).all()

        total_customers = len(customers)
        total_leads = len(leads)
        converted_leads = sum(1 for l in leads if l.status == "Converted")
        lost_leads = sum(1 for l in leads if l.status == "Lost")
        conversion_rate = (
            round((converted_leads / total_leads) * 100.0, 2) if total_leads else 0.0
        )

        won_deals = [d for d in deals if d.stage == "Closed Won"]
        total_sales_revenue = round(sum(float(d.deal_value or 0) for d in won_deals), 2)

        pending_followups = sum(
            1 for f in followups if f.status in ("Pending", "Overdue")
        )
        overdue_followups = sum(1 for f in followups if f.status == "Overdue")

        high_priority_leads = 0
        priority_counts = {"High Priority": 0, "Medium Priority": 0, "Low Priority": 0}
        for lead in leads:
            latest = lead.latest_prediction
            if latest:
                priority_counts[latest.priority] = (
                    priority_counts.get(latest.priority, 0) + 1
                )
                if latest.priority == "High Priority":
                    high_priority_leads += 1

        # 1. Lead conversion distribution
        active_count = total_leads - converted_leads - lost_leads
        lead_conversion_distribution = [
            {"name": "Converted", "value": converted_leads},
            {"name": "Active Pipeline", "value": active_count},
            {"name": "Lost", "value": lost_leads},
        ]

        # 2. Monthly sales revenue from Closed Won deals
        monthly_revenue_map = defaultdict(float)
        monthly_deals_map = defaultdict(int)
        for deal in won_deals:
            dt = deal.closed_at or deal.created_at
            if dt:
                key = dt.strftime("%Y-%m")
                monthly_revenue_map[key] += float(deal.deal_value or 0)
                monthly_deals_map[key] += 1

        monthly_sales_revenue = [
            {
                "month": month,
                "revenue": round(monthly_revenue_map[month], 2),
                "deals": monthly_deals_map[month],
            }
            for month in sorted(monthly_revenue_map.keys())
        ]

        # 3. Lead source analysis
        source_stats = defaultdict(
            lambda: {"total": 0, "converted": 0, "expected_value": 0.0}
        )
        for lead in leads:
            s = source_stats[lead.lead_source]
            s["total"] += 1
            if lead.status == "Converted":
                s["converted"] += 1
            s["expected_value"] += float(lead.expected_deal_value or 0)

        lead_source_analysis = [
            {
                "source": source,
                "total": stats["total"],
                "converted": stats["converted"],
                "conversion_rate": (
                    round((stats["converted"] / stats["total"]) * 100.0, 1)
                    if stats["total"]
                    else 0.0
                ),
                "expected_value": round(stats["expected_value"], 2),
            }
            for source, stats in sorted(
                source_stats.items(), key=lambda kv: kv[1]["total"], reverse=True
            )
        ]

        # 4. Lead status distribution
        status_counts = {st: 0 for st in VALID_LEAD_STATUSES}
        for lead in leads:
            status_counts[lead.status] = status_counts.get(lead.status, 0) + 1
        lead_status_distribution = [
            {"status": st, "count": status_counts[st]} for st in VALID_LEAD_STATUSES
        ]

        # 5. Employee performance
        employee_performance = []
        for emp in employees:
            emp_leads = [l for l in leads if l.assigned_employee_id == emp.id]
            emp_converted = sum(1 for l in emp_leads if l.status == "Converted")
            emp_revenue = sum(
                float(d.deal_value or 0)
                for d in won_deals
                if d.assigned_employee_id == emp.id
            )
            emp_followups_done = sum(
                1
                for f in followups
                if f.assigned_employee_id == emp.id and f.status == "Completed"
            )
            if emp_leads or emp_revenue or emp.role == "Sales Employee":
                employee_performance.append(
                    {
                        "employee_id": emp.id,
                        "name": emp.full_name,
                        "role": emp.role,
                        "assigned_leads": len(emp_leads),
                        "converted_leads": emp_converted,
                        "conversion_rate": (
                            round((emp_converted / len(emp_leads)) * 100.0, 1)
                            if emp_leads
                            else 0.0
                        ),
                        "revenue": round(emp_revenue, 2),
                        "completed_followups": emp_followups_done,
                    }
                )
        employee_performance.sort(key=lambda x: x["revenue"], reverse=True)

        # Upcoming / overdue reminders for dashboard preview
        upcoming_followups = [
            f.to_dict()
            for f in sorted(
                [fu for fu in followups if fu.status in ("Pending", "Overdue")],
                key=lambda x: x.due_date,
            )[:6]
        ]

        # Top high-probability active leads
        top_predicted_leads = []
        for lead in leads:
            if lead.status not in ("Converted", "Lost") and lead.latest_prediction:
                top_predicted_leads.append(lead.to_dict())
        top_predicted_leads.sort(
            key=lambda x: x["latest_prediction"]["conversion_probability"],
            reverse=True,
        )

        return {
            "kpis": {
                "total_customers": total_customers,
                "total_leads": total_leads,
                "converted_leads": converted_leads,
                "lost_leads": lost_leads,
                "lead_conversion_rate": conversion_rate,
                "total_sales_revenue": total_sales_revenue,
                "pending_followups": pending_followups,
                "overdue_followups": overdue_followups,
                "high_priority_leads": high_priority_leads,
            },
            "charts": {
                "lead_conversion_distribution": lead_conversion_distribution,
                "monthly_sales_revenue": monthly_sales_revenue,
                "lead_source_analysis": lead_source_analysis,
                "lead_status_distribution": lead_status_distribution,
                "employee_performance": employee_performance,
                "priority_distribution": [
                    {"priority": k, "count": v} for k, v in priority_counts.items()
                ],
            },
            "upcoming_followups": upcoming_followups,
            "top_predicted_leads": top_predicted_leads[:5],
        }, 200
