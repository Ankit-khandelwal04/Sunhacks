"""
Data Initializer Service — v4.1
Initializes v4 services (Cost, Predictions, Alerts) with historical audit data on startup.

This ensures that the dashboard shows real data even after server restarts.
"""

import logging
from typing import List, Dict
from datetime import datetime

from database.audit_store import get_audit_history, _DB_AVAILABLE
from app.services.cost_engine import record_cost_event
from app.services.prediction_engine import record_for_prediction
from app.services.alert_service import check_and_trigger_alerts

logger = logging.getLogger(__name__)


def initialize_from_audit_history(limit: int = 1000) -> Dict:
    """
    Initialize v4 services with historical audit data.
    
    This function:
    1. Loads recent audit history from database
    2. Replays events through cost engine
    3. Replays events through prediction engine
    4. Generates alerts for critical patterns
    
    Args:
        limit: Maximum number of historical events to process
        
    Returns:
        Dict with initialization stats
    """
    if not _DB_AVAILABLE:
        logger.warning("[DataInitializer] Database not available, skipping initialization")
        return {
            "initialized": False,
            "reason": "database_unavailable",
            "events_processed": 0,
        }
    
    try:
        logger.info(f"[DataInitializer] Loading last {limit} audit events...")
        
        # Get audit history (returns List[Dict])
        entries = get_audit_history(limit=limit)
        
        if not entries:
            logger.info("[DataInitializer] No audit history found")
            return {
                "initialized": True,
                "events_processed": 0,
                "cost_events": 0,
                "prediction_events": 0,
                "alerts_generated": 0,
            }
        
        logger.info(f"[DataInitializer] Processing {len(entries)} historical events...")
        
        cost_count = 0
        prediction_count = 0
        alert_count = 0
        
        # Process each entry
        for entry in entries:
            agent_id = entry.get("agent_id", "unknown")
            decision = entry.get("decision", "ALLOW")
            risk_score = entry.get("risk_score", 0)
            chain_id = entry.get("chain_id")
            
            # Record cost event
            try:
                record_cost_event(
                    agent_id=agent_id,
                    decision=decision,
                    risk_score=risk_score,
                    chain_id=chain_id,
                )
                cost_count += 1
            except Exception as e:
                logger.error(f"[DataInitializer] Error recording cost event: {e}")
            
            # Record prediction event (builds history for forecasting)
            try:
                record_for_prediction(
                    agent_id=agent_id,
                    risk_score=risk_score,
                    decision=decision,
                )
                prediction_count += 1
            except Exception as e:
                logger.error(f"[DataInitializer] Error recording prediction event: {e}")
            
            # Check for alert conditions
            try:
                alerts = check_and_trigger_alerts(
                    agent_id=agent_id,
                    decision=decision,
                    risk_score=risk_score,
                )
                alert_count += len(alerts)
            except Exception as e:
                logger.error(f"[DataInitializer] Error generating alerts: {e}")
        
        logger.info(
            f"[DataInitializer] Initialization complete: "
            f"{len(entries)} events processed, "
            f"{cost_count} cost events, "
            f"{prediction_count} prediction events, "
            f"{alert_count} alerts generated"
        )
        
        return {
            "initialized": True,
            "events_processed": len(entries),
            "cost_events": cost_count,
            "prediction_events": prediction_count,
            "alerts_generated": alert_count,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        
    except Exception as e:
        logger.error(f"[DataInitializer] Initialization failed: {e}")
        return {
            "initialized": False,
            "reason": str(e),
            "events_processed": 0,
        }


def get_initialization_status() -> Dict:
    """
    Get the current initialization status.
    
    Returns:
        Dict with initialization stats
    """
    from app.services.cost_engine import _event_count as cost_events
    from app.services.prediction_engine import _risk_history
    from app.services.alert_service import get_alerts
    
    try:
        # Count agents with prediction history
        agents_with_predictions = len(_risk_history)
        
        # Get total alerts
        alerts_result = get_alerts()
        total_alerts = len(alerts_result.get("alerts", []))
        
        return {
            "cost_events_tracked": cost_events,
            "agents_with_predictions": agents_with_predictions,
            "total_alerts": total_alerts,
            "status": "initialized" if cost_events > 0 else "empty",
        }
    except Exception as e:
        logger.error(f"[DataInitializer] Error getting status: {e}")
        return {
            "status": "error",
            "error": str(e),
        }
