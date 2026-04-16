"""
Business Impact Report Service.

Generates an executive-level summary of platform health, risk exposure,
and actionable recommendations.
"""

from __future__ import annotations

from collections import Counter
from io import BytesIO
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.agent import Agent
from app.models.log import AgentLog
from app.models.risk import RiskAssessment
from app.utils.constants import RISK_COST_PER_EVENT

logger = get_logger(__name__)

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False
    logger.warning("openpyxl not installed. Excel export will not be available.")


def generate_summary(db: Session) -> dict:
    """
    Build a business impact report from current data.

    Returns a dict matching ``ReportSummary`` schema.
    """
    # ── Agent counts ──────────────────────────────────────
    total_agents = db.query(Agent).count()
    active_agents = db.query(Agent).filter(Agent.is_active.is_(True)).count()
    blocked_agents = db.query(Agent).filter(Agent.is_blocked.is_(True)).count()

    # ── Log counts ────────────────────────────────────────
    total_logs = db.query(AgentLog).count()

    # ── Risk events ───────────────────────────────────────
    high_risk_events = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.level.in_(["HIGH", "CRITICAL"]))
        .count()
    )
    critical_risk_events = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.level == "CRITICAL")
        .count()
    )

    # ── Financial exposure ────────────────────────────────
    risk_exposure_raw = float(high_risk_events * RISK_COST_PER_EVENT)
    risk_exposure = _format_inr(risk_exposure_raw)

    # ── Top risks (most frequent actions in blocked logs) ─
    blocked_logs = (
        db.query(AgentLog.action)
        .filter(AgentLog.status == "blocked")
        .all()
    )
    action_counter = Counter(row[0] for row in blocked_logs)
    top_risks = [action for action, _ in action_counter.most_common(5)]
    if not top_risks:
        # Fallback: most common actions from high-risk agents
        risky_agent_ids = (
            db.query(RiskAssessment.agent_id)
            .filter(RiskAssessment.level.in_(["HIGH", "CRITICAL"]))
            .distinct()
            .all()
        )
        risky_ids = [r[0] for r in risky_agent_ids]
        if risky_ids:
            risky_logs = (
                db.query(AgentLog.action)
                .filter(AgentLog.agent_id.in_(risky_ids))
                .all()
            )
            action_counter = Counter(row[0] for row in risky_logs)
            top_risks = [action for action, _ in action_counter.most_common(5)]

    # ── Top risky agents ──────────────────────────────────
    risky_agents_query = (
        db.query(
            RiskAssessment.agent_id,
            func.count(RiskAssessment.id).label("cnt"),
        )
        .filter(RiskAssessment.level.in_(["HIGH", "CRITICAL"]))
        .group_by(RiskAssessment.agent_id)
        .order_by(func.count(RiskAssessment.id).desc())
        .limit(5)
        .all()
    )
    top_risky_agents = [row[0] for row in risky_agents_query]

    # ── Average trust score ───────────────────────────────
    avg_trust = db.query(func.avg(Agent.trust_score)).scalar()
    avg_trust_score = round(float(avg_trust), 1) if avg_trust is not None else None

    # ── Recommendation ────────────────────────────────────
    recommendation = _generate_recommendation(
        blocked_agents=blocked_agents,
        high_risk_events=high_risk_events,
        top_risks=top_risks,
        avg_trust_score=avg_trust_score,
    )

    return {
        "total_agents": total_agents,
        "active_agents": active_agents,
        "blocked_agents": blocked_agents,
        "total_logs": total_logs,
        "high_risk_events": high_risk_events,
        "critical_risk_events": critical_risk_events,
        "risk_exposure": risk_exposure,
        "risk_exposure_raw": risk_exposure_raw,
        "top_risks": top_risks,
        "top_risky_agents": top_risky_agents,
        "recommendation": recommendation,
        "avg_trust_score": avg_trust_score,
    }


def _format_inr(amount: float) -> str:
    """Format a number as Indian Rupees with commas."""
    if amount == 0:
        return "Rs.0"
    # Indian numbering: 1,00,000
    s = str(int(amount))
    if len(s) <= 3:
        return f"Rs.{s}"
    last3 = s[-3:]
    rest = s[:-3]
    parts = []
    while rest:
        parts.append(rest[-2:])
        rest = rest[:-2]
    parts.reverse()
    return f"Rs.{','.join(parts)},{last3}"


def _generate_recommendation(
    blocked_agents: int,
    high_risk_events: int,
    top_risks: list[str],
    avg_trust_score: float | None,
) -> str:
    """Generate a contextual recommendation string."""
    if high_risk_events == 0 and blocked_agents == 0:
        return "System is operating within safe parameters. Continue monitoring."

    parts: list[str] = []

    if blocked_agents > 0:
        parts.append(f"Review {blocked_agents} blocked agent(s) for reinstatement or decommission.")

    if high_risk_events > 5:
        parts.append("Consider tightening governance policies to reduce high-risk events.")

    if top_risks:
        parts.append(f"Top risk patterns: {', '.join(top_risks[:3])}. Add targeted policies.")

    if avg_trust_score is not None and avg_trust_score < 60:
        parts.append("Average trust is low. Audit agent configurations.")

    return " ".join(parts) if parts else "Monitor trends and review policies periodically."


def generate_excel_report(report_data: dict) -> BytesIO:
    """
    Generate an Excel file from the CEO report data with weekly breakdown.
    No colors - plain black text on white background.
    
    Args:
        report_data: Dictionary containing the business report data
        
    Returns:
        BytesIO: Excel file as bytes stream
    """
    if not EXCEL_AVAILABLE:
        raise ImportError("openpyxl is required for Excel export. Install with: pip install openpyxl")
    
    # Import audit store to get weekly data
    from database.audit_store import get_audit_history
    from datetime import datetime, timedelta
    
    wb = Workbook()
    ws = wb.active
    ws.title = "CEO Report"
    
    # Define simple styles - NO COLORS, just borders
    header_font = Font(bold=True, size=14)
    section_font = Font(bold=True, size=12)
    bold_font = Font(bold=True)
    
    border = Border(
        left=Side(style='thin', color='000000'),
        right=Side(style='thin', color='000000'),
        top=Side(style='thin', color='000000'),
        bottom=Side(style='thin', color='000000')
    )
    
    # Title
    ws.merge_cells('A1:E1')
    title_cell = ws['A1']
    title_cell.value = "AI Governance & Observability Platform - Executive Report"
    title_cell.font = header_font
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    title_cell.border = border
    ws.row_dimensions[1].height = 30
    
    # Report metadata
    row = 2
    ws[f'A{row}'] = "Report Generated:"
    ws[f'B{row}'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    ws[f'A{row}'].font = bold_font
    ws[f'A{row}'].border = border
    ws[f'B{row}'].border = border
    
    row += 1
    ws[f'A{row}'] = "Period:"
    ws[f'B{row}'] = "Last 7 Days (Weekly Report)"
    ws[f'A{row}'].font = bold_font
    ws[f'A{row}'].border = border
    ws[f'B{row}'].border = border
    
    # Fetch weekly data (last 7 days)
    weekly_data = get_audit_history(limit=10000)  # Get all recent data
    
    # Filter for last 7 days
    from datetime import timedelta
    seven_days_ago = datetime.now() - timedelta(days=7)
    weekly_events = []
    for event in weekly_data:
        try:
            timestamp_str = event.get('timestamp', '')
            # Handle both 'Z' suffix and '+00:00' timezone formats
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str[:-1]  # Remove 'Z'
            event_time = datetime.fromisoformat(timestamp_str)
            if event_time >= seven_days_ago:
                weekly_events.append(event)
        except Exception as e:
            # Skip events with invalid timestamps
            continue
    
    # Calculate weekly statistics
    total_weekly = len(weekly_events)
    allowed_weekly = sum(1 for e in weekly_events if e.get('decision') == 'ALLOW')
    warned_weekly = sum(1 for e in weekly_events if e.get('decision') == 'WARN')
    blocked_weekly = sum(1 for e in weekly_events if e.get('decision') == 'BLOCK')
    avg_risk_weekly = sum(e.get('risk_score', 0) for e in weekly_events) / max(total_weekly, 1)
    high_risk_weekly = sum(1 for e in weekly_events if e.get('risk_score', 0) >= 70)
    
    # Key Metrics Section
    row += 2
    ws.merge_cells(f'A{row}:E{row}')
    metrics_header = ws[f'A{row}']
    metrics_header.value = "WEEKLY KEY METRICS (Last 7 Days)"
    metrics_header.font = section_font
    metrics_header.alignment = Alignment(horizontal='center', vertical='center')
    metrics_header.border = border
    ws.row_dimensions[row].height = 25
    
    row += 1
    metrics = [
        ("Total Evaluations", total_weekly),
        ("Allowed Actions", allowed_weekly),
        ("Warned Actions", warned_weekly),
        ("Blocked Actions", blocked_weekly),
        ("High Risk Events (≥70)", high_risk_weekly),
        ("Average Risk Score", f"{avg_risk_weekly:.1f}"),
        ("Compliance Rate %", f"{((allowed_weekly + warned_weekly) / max(total_weekly, 1) * 100):.1f}%"),
    ]
    
    for metric_name, metric_value in metrics:
        ws[f'A{row}'] = metric_name
        ws[f'B{row}'] = metric_value
        ws[f'A{row}'].font = bold_font
        ws[f'A{row}'].border = border
        ws[f'B{row}'].border = border
        row += 1
    
    # Daily Breakdown Section
    row += 1
    ws.merge_cells(f'A{row}:E{row}')
    daily_header = ws[f'A{row}']
    daily_header.value = "DAILY BREAKDOWN (Last 7 Days)"
    daily_header.font = section_font
    daily_header.alignment = Alignment(horizontal='center', vertical='center')
    daily_header.border = border
    ws.row_dimensions[row].height = 25
    
    row += 1
    # Table headers
    headers = ["Date", "Total", "Allowed", "Warned", "Blocked", "Avg Risk"]
    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col_idx)
        cell.value = header
        cell.font = bold_font
        cell.border = border
        cell.alignment = Alignment(horizontal='center')
    
    # Group events by day
    from collections import defaultdict
    daily_stats = defaultdict(lambda: {'total': 0, 'allow': 0, 'warn': 0, 'block': 0, 'risk_sum': 0})
    
    for event in weekly_events:
        try:
            timestamp_str = event.get('timestamp', '')
            if timestamp_str.endswith('Z'):
                timestamp_str = timestamp_str[:-1]
            event_time = datetime.fromisoformat(timestamp_str)
            date_key = event_time.strftime('%Y-%m-%d')
            daily_stats[date_key]['total'] += 1
            decision = event.get('decision', 'ALLOW')
            if decision == 'ALLOW':
                daily_stats[date_key]['allow'] += 1
            elif decision == 'WARN':
                daily_stats[date_key]['warn'] += 1
            elif decision == 'BLOCK':
                daily_stats[date_key]['block'] += 1
            daily_stats[date_key]['risk_sum'] += event.get('risk_score', 0)
        except Exception as e:
            continue
    
    # Sort by date and add to Excel
    row += 1
    for date_str in sorted(daily_stats.keys(), reverse=True)[:7]:
        stats = daily_stats[date_str]
        avg_risk = stats['risk_sum'] / max(stats['total'], 1)
        
        ws[f'A{row}'] = date_str
        ws[f'B{row}'] = stats['total']
        ws[f'C{row}'] = stats['allow']
        ws[f'D{row}'] = stats['warn']
        ws[f'E{row}'] = stats['block']
        ws[f'F{row}'] = f"{avg_risk:.1f}"
        
        for col in ['A', 'B', 'C', 'D', 'E', 'F']:
            ws[f'{col}{row}'].border = border
            ws[f'{col}{row}'].alignment = Alignment(horizontal='center')
        row += 1
    
    # Top Agents by Activity (Weekly)
    row += 1
    ws.merge_cells(f'A{row}:E{row}')
    agents_header = ws[f'A{row}']
    agents_header.value = "TOP AGENTS BY ACTIVITY (Last 7 Days)"
    agents_header.font = section_font
    agents_header.alignment = Alignment(horizontal='center', vertical='center')
    agents_header.border = border
    ws.row_dimensions[row].height = 25
    
    row += 1
    ws[f'A{row}'] = "Agent ID"
    ws[f'B{row}'] = "Total Events"
    ws[f'C{row}'] = "Blocks"
    ws[f'D{row}'] = "Avg Risk"
    for col in ['A', 'B', 'C', 'D']:
        ws[f'{col}{row}'].font = bold_font
        ws[f'{col}{row}'].border = border
        ws[f'{col}{row}'].alignment = Alignment(horizontal='center')
    
    # Calculate agent statistics
    agent_stats = defaultdict(lambda: {'total': 0, 'blocks': 0, 'risk_sum': 0})
    for event in weekly_events:
        agent_id = event.get('agent_id', 'unknown')
        agent_stats[agent_id]['total'] += 1
        if event.get('decision') == 'BLOCK':
            agent_stats[agent_id]['blocks'] += 1
        agent_stats[agent_id]['risk_sum'] += event.get('risk_score', 0)
    
    # Sort by total events and get top 10
    top_agents = sorted(agent_stats.items(), key=lambda x: x[1]['total'], reverse=True)[:10]
    
    row += 1
    for agent_id, stats in top_agents:
        avg_risk = stats['risk_sum'] / max(stats['total'], 1)
        ws[f'A{row}'] = agent_id
        ws[f'B{row}'] = stats['total']
        ws[f'C{row}'] = stats['blocks']
        ws[f'D{row}'] = f"{avg_risk:.1f}"
        for col in ['A', 'B', 'C', 'D']:
            ws[f'{col}{row}'].border = border
            ws[f'{col}{row}'].alignment = Alignment(horizontal='center')
        row += 1
    
    # Top Risk Patterns (Weekly)
    row += 1
    ws.merge_cells(f'A{row}:E{row}')
    risk_header = ws[f'A{row}']
    risk_header.value = "TOP RISK PATTERNS (Last 7 Days)"
    risk_header.font = section_font
    risk_header.alignment = Alignment(horizontal='center', vertical='center')
    risk_header.border = border
    ws.row_dimensions[row].height = 25
    
    row += 1
    # Extract risk patterns from blocked events
    blocked_events = [e for e in weekly_events if e.get('decision') == 'BLOCK']
    risk_patterns = Counter()
    for event in blocked_events:
        action = event.get('action', 'Unknown')
        # Extract first 50 chars as pattern
        pattern = action[:50] if len(action) > 50 else action
        risk_patterns[pattern] += 1
    
    if risk_patterns:
        ws[f'A{row}'] = "Risk Pattern"
        ws[f'B{row}'] = "Occurrences"
        ws[f'A{row}'].font = bold_font
        ws[f'B{row}'].font = bold_font
        ws[f'A{row}'].border = border
        ws[f'B{row}'].border = border
        
        row += 1
        for pattern, count in risk_patterns.most_common(10):
            ws[f'A{row}'] = pattern
            ws[f'B{row}'] = count
            ws[f'A{row}'].border = border
            ws[f'B{row}'].border = border
            row += 1
    else:
        ws[f'A{row}'] = "No high-risk patterns detected in the last 7 days"
        ws[f'A{row}'].border = border
        ws.merge_cells(f'A{row}:E{row}')
        row += 1
    
    # Executive Summary
    row += 1
    ws.merge_cells(f'A{row}:E{row}')
    summary_header = ws[f'A{row}']
    summary_header.value = "EXECUTIVE SUMMARY"
    summary_header.font = section_font
    summary_header.alignment = Alignment(horizontal='center', vertical='center')
    summary_header.border = border
    ws.row_dimensions[row].height = 25
    
    row += 1
    ws.merge_cells(f'A{row}:E{row+3}')
    summary_cell = ws[f'A{row}']
    
    # Generate summary text
    summary_text = f"""Weekly Governance Report Summary:

• Total evaluations in the last 7 days: {total_weekly}
• Blocked actions: {blocked_weekly} ({(blocked_weekly/max(total_weekly,1)*100):.1f}%)
• High-risk events: {high_risk_weekly} ({(high_risk_weekly/max(total_weekly,1)*100):.1f}%)
• Average risk score: {avg_risk_weekly:.1f}/100
• Compliance rate: {((allowed_weekly + warned_weekly) / max(total_weekly, 1) * 100):.1f}%

Recommendation: {report_data.get('recommendation', 'Continue monitoring governance metrics and review policies as needed.')}
"""
    
    summary_cell.value = summary_text
    summary_cell.alignment = Alignment(wrap_text=True, vertical='top')
    summary_cell.border = border
    ws.row_dimensions[row].height = 120
    
    # Adjust column widths
    ws.column_dimensions['A'].width = 30
    ws.column_dimensions['B'].width = 20
    ws.column_dimensions['C'].width = 15
    ws.column_dimensions['D'].width = 15
    ws.column_dimensions['E'].width = 15
    ws.column_dimensions['F'].width = 15
    
    # Save to BytesIO
    excel_file = BytesIO()
    wb.save(excel_file)
    excel_file.seek(0)
    
    return excel_file

