"""
Business Report & CEO Dashboard Routes.
GET /api/v1/report/summary  — Executive business impact report
GET /api/v1/report/risk     — Risk breakdown report
GET /api/v1/report/download — Download CEO report as Excel
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.services.agent_service import build_business_report
from app.services.trust_service import get_all_trust_scores
from database.audit_store import get_audit_stats, get_audit_history
from app.utils.response import success_response, error_response
from app.services.report_service import generate_excel_report
from datetime import datetime

router = APIRouter(prefix="/api/v1/report", tags=["Business Reports"])


@router.get(
    "/summary",
    summary="CEO Business Impact Report",
    description=(
        "Executive-level summary: total requests, blocked actions, financial risk exposure, "
        "top risks, agent trust scores, and governance recommendations."
    )
)
async def business_summary():
    """
    Returns a business-intelligence report including:
    - Total governance decisions
    - Financial risk exposure (INR)
    - Estimated losses prevented
    - Top risk categories
    - Agent trust summary
    - Actionable recommendation
    """
    try:
        report = build_business_report()
        return success_response(data=report)
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/risk",
    summary="Risk Breakdown Report",
    description="Detailed risk analysis: distribution of ALLOW/WARN/BLOCK, average scores."
)
async def risk_breakdown():
    """Technical risk distribution report for security teams."""
    try:
        stats = get_audit_stats()
        total = stats["total"] or 1  # avoid division by zero

        return success_response(data={
            "decision_distribution": {
                "ALLOW": {
                    "count": stats["allowed"],
                    "percentage": round(stats["allowed"] / total * 100, 1)
                },
                "WARN": {
                    "count": stats["warned"],
                    "percentage": round(stats["warned"] / total * 100, 1)
                },
                "BLOCK": {
                    "count": stats["blocked"],
                    "percentage": round(stats["blocked"] / total * 100, 1)
                },
            },
            "risk_metrics": {
                "average_risk_score": stats["avg_risk"],
                "high_risk_events":   stats["high_risk"],
                "high_risk_rate":     round(stats["high_risk"] / total * 100, 1),
            },
            "agent_risk_profile": stats.get("top_agents", []),
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/trust",
    summary="Agent Trust Report",
    description="Summary of all agent trust scores for governance oversight."
)
async def trust_report():
    try:
        scores = get_all_trust_scores()
        trusted   = [s for s in scores if s["level"] == "TRUSTED"]
        caution   = [s for s in scores if s["level"] == "CAUTION"]
        untrusted = [s for s in scores if s["level"] == "UNTRUSTED"]
        return success_response(data={
            "total_agents":    len(scores),
            "trusted":         len(trusted),
            "caution":         len(caution),
            "untrusted":       len(untrusted),
            "agent_profiles":  scores,
        })
    except Exception as e:
        return error_response(str(e), status_code=500)


@router.get(
    "/download",
    summary="Download CEO Report as Excel",
    description="Generate and download the CEO business report in Excel format (.xlsx)"
)
async def download_report():
    """
    Generate an Excel file with the CEO business report data.
    Returns a downloadable .xlsx file.
    """
    try:
        report = build_business_report()
        excel_file = generate_excel_report(report)
        
        filename = f"CEO_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return StreamingResponse(
            excel_file,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        return error_response(str(e), status_code=500)

