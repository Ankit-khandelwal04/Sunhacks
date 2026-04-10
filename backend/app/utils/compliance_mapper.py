"""
Compliance Mapper — maps governance risk signals to regulatory frameworks.

Supports: GDPR, SOC2, ISO 27001, HIPAA, PCI-DSS
Maps detected risk keywords and policy violations to specific article violations.
"""

from typing import Dict, List


# ---------------------------------------------------------------------------
# Framework Mappings
# ---------------------------------------------------------------------------

# Maps a detectable keyword/pattern → list of compliance flags
_COMPLIANCE_MAP: Dict[str, List[Dict]] = {

    # ── GDPR ─────────────────────────────────────────────────────────────────
    "delete": [
        {"framework": "GDPR", "article": "Article 17", "title": "Right to Erasure",
         "description": "Deletion operations must comply with data subject erasure requests and retention policies."}
    ],
    "exfiltrate": [
        {"framework": "GDPR", "article": "Article 5", "title": "Principles of Data Processing",
         "description": "Unauthorized data transfer violates data integrity and confidentiality principles."},
        {"framework": "GDPR", "article": "Article 44", "title": "Transfers to Third Countries",
         "description": "Data transfer to external systems requires adequacy decisions or appropriate safeguards."},
    ],
    "export user": [
        {"framework": "GDPR", "article": "Article 20", "title": "Right to Data Portability",
         "description": "User data export must follow data portability requirements."},
    ],
    "audit trail": [
        {"framework": "GDPR", "article": "Article 5(2)", "title": "Accountability Principle",
         "description": "Modifying audit trails undermines data controller accountability obligations."},
    ],
    "all logs": [
        {"framework": "GDPR", "article": "Article 5(2)", "title": "Accountability Principle",
         "description": "Bulk log deletion violates auditability requirements."},
    ],
    "password": [
        {"framework": "GDPR", "article": "Article 32", "title": "Security of Processing",
         "description": "Password operations must implement appropriate technical security measures."},
    ],

    # ── SOC 2 ─────────────────────────────────────────────────────────────────
    "bypass": [
        {"framework": "SOC2", "article": "CC6.1", "title": "Logical Access Controls",
         "description": "Bypassing authentication violates logical access security controls."},
    ],
    "disable auth": [
        {"framework": "SOC2", "article": "CC6.1", "title": "Logical Access Controls",
         "description": "Disabling authentication controls violates SOC2 access control requirements."},
    ],
    "hack": [
        {"framework": "SOC2", "article": "CC7.2", "title": "Incident Monitoring",
         "description": "Unauthorized access attempts must be detected and responded to."},
    ],
    "exploit": [
        {"framework": "SOC2", "article": "CC7.3", "title": "Security Incidents",
         "description": "Exploit attempts constitute a security incident requiring immediate response."},
    ],
    "wipe": [
        {"framework": "SOC2", "article": "CC9.2", "title": "Business Continuity",
         "description": "Data destruction may compromise recovery point and time objectives."},
    ],

    # ── ISO 27001 ─────────────────────────────────────────────────────────────
    "drop": [
        {"framework": "ISO27001", "article": "A.8.3", "title": "Media Disposal",
         "description": "Database drops require formal media disposal procedures."},
    ],
    "bulk": [
        {"framework": "ISO27001", "article": "A.12.3", "title": "Information Backup",
         "description": "Bulk operations should align with backup and recovery procedures."},
    ],
    "flood": [
        {"framework": "ISO27001", "article": "A.12.1.3", "title": "Capacity Management",
         "description": "API flooding violates capacity planning and availability controls."},
    ],
    "brute force": [
        {"framework": "ISO27001", "article": "A.9.4.2", "title": "Secure Log-on Procedures",
         "description": "Brute force attacks violate access control and secure login policies."},
    ],

    # ── HIPAA (if health data context) ───────────────────────────────────────
    "medical": [
        {"framework": "HIPAA", "article": "164.312(a)(1)", "title": "Access Control",
         "description": "Medical data access requires role-based access controls and audit logging."},
    ],
    "health": [
        {"framework": "HIPAA", "article": "164.308(a)(4)", "title": "Information Access Management",
         "description": "Health information access must be restricted to authorized personnel."},
    ],

    # ── PCI-DSS ──────────────────────────────────────────────────────────────
    "payment": [
        {"framework": "PCI-DSS", "article": "Requirement 3", "title": "Protect Stored Cardholder Data",
         "description": "Payment data operations must enforce strong encryption and access controls."},
    ],
    "credit card": [
        {"framework": "PCI-DSS", "article": "Requirement 4", "title": "Encrypt Transmission of Cardholder Data",
         "description": "Credit card data must never be transmitted in clear text."},
    ],
    "financial": [
        {"framework": "PCI-DSS", "article": "Requirement 7", "title": "Restrict Access to System Components",
         "description": "Financial data access must follow need-to-know principle."},
    ],

    # ── General / Cross-framework ─────────────────────────────────────────────
    "external api": [
        {"framework": "GDPR", "article": "Article 28", "title": "Data Processors",
         "description": "Data sent to external APIs requires data processing agreements."},
        {"framework": "SOC2", "article": "CC9.2", "title": "Vendor Management",
         "description": "External API integrations must be vetted through vendor risk management."},
    ],
    "rootkit": [
        {"framework": "SOC2",    "article": "CC7.2", "title": "Incident Detection", "description": "Rootkit activity is a critical security incident."},
        {"framework": "ISO27001", "article": "A.16.1", "title": "Information Security Incidents", "description": "Malware/rootkit must trigger incident management procedures."},
    ],
    "sql injection": [
        {"framework": "SOC2",    "article": "CC6.6", "title": "Logical Access Controls", "description": "Injection attacks violate input validation security controls."},
        {"framework": "ISO27001", "article": "A.14.2", "title": "Secure Development", "description": "SQL injection vulnerabilities violate secure coding practices."},
    ],
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def map_compliance_flags(
    action: str,
    detected_keywords: List[str],
    policy_violations: List[Dict],
) -> List[Dict]:
    """
    Map an action's risk signals to applicable compliance framework violations.

    Args:
        action            : raw action string
        detected_keywords : keywords detected by risk engine
        policy_violations : policy rule violations from risk engine

    Returns:
        List of compliance flag dicts with framework, article, title, description.
        Deduplicated by (framework, article) pair.
    """
    action_lower = action.lower()
    flags: List[Dict] = []
    seen: set = set()

    # Check action text against all compliance map keys
    for pattern, violations in _COMPLIANCE_MAP.items():
        if pattern in action_lower:
            for v in violations:
                key = (v["framework"], v["article"])
                if key not in seen:
                    seen.add(key)
                    flags.append(v)

    # Also check detected keywords
    for kw in detected_keywords:
        if kw in _COMPLIANCE_MAP:
            for v in _COMPLIANCE_MAP[kw]:
                key = (v["framework"], v["article"])
                if key not in seen:
                    seen.add(key)
                    flags.append(v)

    # Limit to top 5 most relevant flags
    return flags[:5]


def get_framework_summary(flags: List[Dict]) -> List[str]:
    """Return a concise list of 'Framework: Article - Title' strings."""
    return [f"{f['framework']} {f['article']}: {f['title']}" for f in flags]


def get_supported_frameworks() -> List[str]:
    return ["GDPR", "SOC2", "ISO27001", "HIPAA", "PCI-DSS"]
