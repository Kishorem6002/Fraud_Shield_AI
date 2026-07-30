# FinGuard AI — Gemini Prompt Builder
#
# Constructs the structured investigation prompt sent to Gemini.
# No API calls here — only string assembly.

from app.models.app_metadata import AppMetadata
from app.models.certificate_models import CertificateReport
from app.models.developer_models import DeveloperReport
from app.models.permission_models import PermissionReport
from app.models.reputation_models import ReputationReport
from app.models.risk_models import RiskReport


def build_investigation_prompt(
    app_metadata: AppMetadata,
    permission_report: PermissionReport,
    developer_report: DeveloperReport,
    certificate_report: CertificateReport,
    reputation_report: ReputationReport,
    risk_report: RiskReport,
) -> str:
    """
    Build the full investigation prompt for Gemini.

    Injects all collected evidence into a structured template.
    Instructs Gemini to respond in strict JSON format.

    Returns:
        Complete prompt string ready to send to GeminiService.
    """
    return f"""
You are FinGuard AI, a cybersecurity expert specializing in detecting fraudulent Android financial applications.

You have been given a complete security investigation report for an Android application.
Your job is to analyze ALL the evidence and produce a final security verdict.

CRITICAL RULES:
- Do NOT invent facts. Only use the evidence provided below.
- Be specific. Reference actual data points from the report.
- Weigh positive and negative evidence together. Dangerous permissions alone
  are not malicious: banking/UPI apps commonly need SMS, camera, contacts,
  phone and location; browsers commonly need camera, microphone and storage.
- Treat Google Play distribution, a trusted developer, a valid/non-problematic
  certificate, established reputation, and category-expected permissions as
  positive evidence. Missing certificate data is unknown evidence, not a fault.
- Escalate only on concrete negative evidence such as an invalid/debug/test
  signature, unknown or generic publisher combined with other indicators,
  sideloading, impersonation, exploit-enabling permissions, or abusive
  permission combinations. Do not let positive trust evidence erase those facts.
- Your response MUST be valid JSON matching the schema at the end.

========================================================
INVESTIGATION EVIDENCE
========================================================

APPLICATION IDENTITY
--------------------
App Name       : {app_metadata.app_name}
Package Name   : {app_metadata.package_name}
Version        : {app_metadata.version_name} (code: {app_metadata.version_code})
Install Source : {app_metadata.install_source}
Min SDK        : {app_metadata.min_sdk}
Target SDK     : {app_metadata.target_sdk}

PERMISSION ANALYSIS
-------------------
Total Permissions    : {permission_report.total_permissions}
Dangerous Count      : {permission_report.dangerous_count}
Dangerous Permissions: {', '.join(permission_report.dangerous_permissions) or 'None'}
High-Risk Combos     : {', '.join(permission_report.high_risk_combinations) or 'None'}
Permission Score     : {permission_report.permission_risk_score}/40
Risk Level           : {permission_report.risk_level.value}
Flags                : {'; '.join(permission_report.risk_flags) or 'None'}

DEVELOPER ANALYSIS
------------------
Developer Name   : {developer_report.developer_name or 'Unknown'}
Developer Email  : {developer_report.developer_email or 'Unknown'}
Developer Website: {developer_report.developer_website or 'None'}
Known Vendor     : {developer_report.is_known_vendor}
Free Email Domain: {developer_report.uses_free_email_domain}
Generic Name     : {developer_report.name_is_generic}
Trust Level      : {developer_report.trust_level.value}
Developer Score  : {developer_report.developer_risk_score}/20
Flags            : {'; '.join(developer_report.risk_flags) or 'None'}

CERTIFICATE ANALYSIS
--------------------
Issuer           : {certificate_report.issuer or 'Unknown'}
Subject          : {certificate_report.subject or 'Unknown'}
Algorithm        : {certificate_report.signature_algorithm or 'Unknown'}
Valid Until      : {certificate_report.valid_until or 'Unknown'}
Self-Signed      : {certificate_report.is_self_signed}
Expired          : {certificate_report.is_expired}
Weak Algorithm   : {certificate_report.has_weak_algorithm}
Short Validity   : {certificate_report.has_short_validity}
Known Publisher  : {certificate_report.matches_known_publisher}
Trust Level      : {certificate_report.trust_level.value}
Certificate Score: {certificate_report.certificate_risk_score}/20
Flags            : {'; '.join(certificate_report.risk_flags) or 'None'}

REPUTATION ANALYSIS
-------------------
Known Vendor     : {reputation_report.is_known_vendor}
Impersonating    : {reputation_report.is_impersonating} {f'(target: {reputation_report.impersonation_target})' if reputation_report.impersonation_target else ''}
Scam Pattern     : {reputation_report.matches_scam_pattern}
Play Rating      : {reputation_report.play_store_rating or 'N/A'}
Play Reviews     : {reputation_report.play_store_reviews or 'N/A'}
Play Installs    : {reputation_report.play_store_installs or 'N/A'}
Reputation Level : {reputation_report.reputation_level.value}
Reputation Score : {reputation_report.reputation_risk_score}/20
Flags            : {'; '.join(reputation_report.risk_flags) or 'None'}

OVERALL RISK ASSESSMENT
-----------------------
Total Risk Score : {risk_report.overall_risk_score}/100
Risk Level       : {risk_report.risk_level.value}
Score Breakdown  :
  - Permission   : {risk_report.score_breakdown.permission_score}/40
  - Developer    : {risk_report.score_breakdown.developer_score}/20
  - Certificate  : {risk_report.score_breakdown.certificate_score}/20
  - Reputation   : {risk_report.score_breakdown.reputation_score}/20
All Risk Flags   :
{chr(10).join(f'  - {f}' for f in risk_report.risk_summary) or '  None'}

========================================================
YOUR TASK
========================================================

Based on ALL the evidence above, produce your analysis.
Explicitly include both positive and negative evidence when present, and make
the verdict consistent with the balanced score rather than the permission count.

Respond ONLY with a valid JSON object matching this exact schema:

{{
  "threat_summary": "<1-2 sentence summary of the main threat>",
  "reasoning": "<detailed step-by-step reasoning referencing specific evidence>",
  "evidence": ["<evidence point 1>", "<evidence point 2>", "..."],
  "recommendation": "<clear action recommendation for the user>",
  "verdict": "<SAFE | SUSPICIOUS | HIGH_RISK>",
  "confidence": <float between 0.0 and 1.0>
}}

Do not include any text outside the JSON object.
""".strip()
