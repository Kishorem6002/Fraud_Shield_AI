# FinGuard AI — Permission Analysis Tool
#
# Reads:
#   state["app_metadata"]  (AppMetadata)
#
# Responsibilities:
#   - Classify every declared permission as NORMAL, SENSITIVE, or DANGEROUS
#   - Count dangerous permissions
#   - Detect high-risk permission combinations, for example:
#       READ_SMS + SEND_SMS + INTERNET
#       CAMERA + RECORD_AUDIO + ACCESS_FINE_LOCATION
#       READ_CONTACTS + READ_CALL_LOG + PROCESS_OUTGOING_CALLS
#   - Assign a permission risk level: LOW / MEDIUM / HIGH / CRITICAL
#   - List specific reasons for each risk flag raised
#
# Writes:
#   state["permission_report"]  (PermissionReport)

import logging
import time
from typing import Dict, List, Set, Tuple

from app.models.app_metadata import AppMetadata
from app.models.permission_models import (
    PermissionCategory,
    PermissionDetail,
    PermissionReport,
    RiskLevel
)

logger = logging.getLogger(__name__)


# Dangerous permissions that are commonly abused by financial fraud apps
DANGEROUS_PERMISSIONS: Set[str] = {
    # SMS - Intercept OTPs and banking alerts
    "android.permission.READ_SMS",
    "android.permission.RECEIVE_SMS",
    "android.permission.SEND_SMS",
    "android.permission.RECEIVE_WAP_PUSH",
    "android.permission.RECEIVE_MMS",
    
    # Contacts - Steal personal data
    "android.permission.READ_CONTACTS",
    "android.permission.WRITE_CONTACTS",
    
    # Call Log - Monitor financial activity
    "android.permission.READ_CALL_LOG",
    "android.permission.WRITE_CALL_LOG",
    
    # Overlay and Accessibility - Phishing overlays
    "android.permission.SYSTEM_ALERT_WINDOW",
    "android.permission.BIND_ACCESSIBILITY_SERVICE",
    
    # Installation - Install more malware
    "android.permission.REQUEST_INSTALL_PACKAGES",
    
    # Phone State
    "android.permission.READ_PHONE_STATE",
    "android.permission.CALL_PHONE",
    "android.permission.ANSWER_PHONE_CALLS",
    "android.permission.PROCESS_OUTGOING_CALLS",
    
    # Location - Track user
    "android.permission.ACCESS_FINE_LOCATION",
    "android.permission.ACCESS_COARSE_LOCATION",
    
    # Camera and Microphone
    "android.permission.CAMERA",
    "android.permission.RECORD_AUDIO",
    
    # Accounts
    "android.permission.GET_ACCOUNTS",
    "android.permission.MANAGE_ACCOUNTS",
    
    # Storage
    "android.permission.READ_EXTERNAL_STORAGE",
    "android.permission.WRITE_EXTERNAL_STORAGE",
    
    # Notification Listener - Capture OTPs from notifications
    "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE",
    
    # Vpn - Intercept network traffic
    "android.permission.BIND_VPN_SERVICE",
}

# Sensitive but not immediately dangerous
SENSITIVE_PERMISSIONS: Set[str] = {
    "android.permission.INTERNET",
    "android.permission.ACCESS_NETWORK_STATE",
    "android.permission.ACCESS_WIFI_STATE",
    "android.permission.BLUETOOTH",
    "android.permission.BLUETOOTH_CONNECT",
    "android.permission.NFC",
    "android.permission.USE_FINGERPRINT",
    "android.permission.USE_BIOMETRIC",
    "android.permission.VIBRATE",
    "android.permission.WAKE_LOCK",
    "android.permission.FOREGROUND_SERVICE",
    "android.permission.RECEIVE_BOOT_COMPLETED",
}

# Financial fraud app specific dangerous permissions (short names)
FINANCIAL_DANGEROUS: Set[str] = {
    "READ_SMS", "RECEIVE_SMS", "SEND_SMS",
    "READ_CONTACTS", "WRITE_CONTACTS",
    "READ_CALL_LOG", "WRITE_CALL_LOG",
    "SYSTEM_ALERT_WINDOW", "BIND_ACCESSIBILITY_SERVICE",
    "REQUEST_INSTALL_PACKAGES",
    "READ_PHONE_STATE", "PROCESS_OUTGOING_CALLS",
    "CAMERA", "RECORD_AUDIO",
    "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION",
    "BIND_NOTIFICATION_LISTENER_SERVICE",
    "BIND_VPN_SERVICE",
}

# High-risk permission combinations that indicate potential fraud
HIGH_RISK_COMBINATIONS: List[Tuple[Set[str], str]] = [
    (
        {"READ_SMS", "RECEIVE_SMS", "SEND_SMS", "INTERNET"},
        "SMS interception with network access - can steal OTPs"
    ),
    (
        {"READ_SMS", "INTERNET"},
        "SMS reading with internet - potential OTP theft"
    ),
    (
        {"READ_CONTACTS", "READ_CALL_LOG", "INTERNET"},
        "Contact and call data exfiltration capability"
    ),
    (
        {"SYSTEM_ALERT_WINDOW", "BIND_ACCESSIBILITY_SERVICE"},
        "Overlay attack capability - can display phishing screens"
    ),
    (
        {"CAMERA", "RECORD_AUDIO", "ACCESS_FINE_LOCATION"},
        "Surveillance capability - camera, mic, and location"
    ),
    (
        {"READ_CONTACTS", "READ_CALL_LOG", "PROCESS_OUTGOING_CALLS"},
        "Complete phone activity monitoring"
    ),
    (
        {"BIND_NOTIFICATION_LISTENER_SERVICE", "INTERNET"},
        "Notification interception with network - can capture OTPs from SMS notifications"
    ),
    (
        {"BIND_ACCESSIBILITY_SERVICE", "INTERNET"},
        "Accessibility hijack with network - can automate UI actions and exfiltrate data"
    ),
    (
        {"REQUEST_INSTALL_PACKAGES", "INTERNET"},
        "Can download and install additional malicious apps"
    ),
]

# These permissions are routine for the corresponding product categories.  They
# remain visible in the report, but are not evidence of malicious behaviour by
# themselves.
CATEGORY_EXPECTED_PERMISSIONS = {
    "financial": {"READ_SMS", "RECEIVE_SMS", "SEND_SMS", "READ_CONTACTS", "CAMERA", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "READ_PHONE_STATE"},
    "browser": {"CAMERA", "RECORD_AUDIO", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"},
    "messaging": {"CAMERA", "RECORD_AUDIO", "READ_CONTACTS", "READ_PHONE_STATE", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION"},
}

FINANCIAL_PACKAGE_MARKERS = ("phonepe", "paytm", "paisa", "upi", "bank", "wallet", "razorpay", "mobikwik", "freecharge")
BROWSER_PACKAGE_MARKERS = ("chrome", "browser", "firefox", "opera", "edge")
MESSAGING_PACKAGE_MARKERS = ("whatsapp", "messenger", "telegram", "signal")


class PermissionTool:
    """
    Analyzes application permissions for security risks.
    
    Classifies permissions, detects dangerous combinations,
    and calculates a permission risk score (0-40).
    """
    
    def __init__(self):
        self._start_time: float = 0.0
    
    def analyze(self, app_metadata: AppMetadata) -> PermissionReport:
        """
        Analyze app permissions and generate a risk report.
        
        Args:
            app_metadata: Application metadata containing permissions list
            
        Returns:
            PermissionReport with classification, risk score, and flags
        """
        self._start_time = time.time()
        logger.info(f"PermissionTool: Starting analysis for {app_metadata.package_name}")
        
        try:
            permissions = app_metadata.permissions or []
            
            # Classify each permission
            permission_details = self._classify_permissions(permissions)
            
            # Count by category
            normal_count = sum(1 for p in permission_details if p.category == PermissionCategory.NORMAL)
            sensitive_count = sum(1 for p in permission_details if p.category == PermissionCategory.SENSITIVE)
            dangerous_count = sum(1 for p in permission_details if p.category == PermissionCategory.DANGEROUS)
            
            # Extract dangerous permission names
            dangerous_permissions = [
                p.name for p in permission_details 
                if p.category == PermissionCategory.DANGEROUS
            ]
            
            # Detect high-risk combinations
            app_category = self._infer_category(app_metadata)
            high_risk_combos = self._detect_combinations(permissions, app_category)
            
            # Calculate risk score
            risk_score, risk_flags = self._calculate_risk_score(
                dangerous_count=dangerous_count,
                dangerous_permissions=dangerous_permissions,
                high_risk_combos=high_risk_combos,
                permission_details=permission_details,
                app_category=app_category,
            )
            
            # Determine risk level
            risk_level = self._determine_risk_level(risk_score)
            
            # Build report
            report = PermissionReport(
                total_permissions=len(permissions),
                normal_count=normal_count,
                sensitive_count=sensitive_count,
                dangerous_count=dangerous_count,
                dangerous_permissions=dangerous_permissions,
                high_risk_combinations=[desc for _, desc in high_risk_combos],
                permission_risk_score=risk_score,
                risk_level=risk_level,
                risk_flags=risk_flags,
                permission_details=permission_details
            )
            
            elapsed = time.time() - self._start_time
            logger.info(f"PermissionTool: Completed in {elapsed:.3f}s - Risk Score: {risk_score}/40")
            
            return report
            
        except Exception as e:
            logger.error(f"PermissionTool: Analysis failed - {e}")
            raise
    
    def _normalize_permission(self, perm: str) -> str:
        """Extract permission name without android.permission prefix."""
        prefix = "android.permission."
        if perm.startswith(prefix):
            return perm[len(prefix):]
        return perm
    
    def _classify_permissions(self, permissions: List[str]) -> List[PermissionDetail]:
        """Classify each permission by category."""
        details = []
        
        for perm in permissions:
            normalized = self._normalize_permission(perm)
            full_name = f"android.permission.{normalized}" if not perm.startswith("android.permission") else perm
            
            # Determine category
            if normalized in FINANCIAL_DANGEROUS or full_name in DANGEROUS_PERMISSIONS:
                category = PermissionCategory.DANGEROUS
                risk_flag = True
                risk_reason = self._get_danger_reason(normalized)
            elif normalized in {p.split(".")[-1] for p in SENSITIVE_PERMISSIONS} or full_name in SENSITIVE_PERMISSIONS:
                category = PermissionCategory.SENSITIVE
                risk_flag = False
                risk_reason = None
            else:
                category = PermissionCategory.NORMAL
                risk_flag = False
                risk_reason = None
            
            details.append(PermissionDetail(
                name=perm,
                category=category,
                risk_flag=risk_flag,
                risk_reason=risk_reason
            ))
        
        return details
    
    def _get_danger_reason(self, perm: str) -> str:
        """Get the risk reason for a dangerous permission."""
        reasons = {
            "READ_SMS": "Can read SMS including OTP and banking alerts",
            "RECEIVE_SMS": "Can intercept incoming SMS messages",
            "SEND_SMS": "Can send SMS (may incur charges or spam)",
            "READ_CONTACTS": "Can steal contact list",
            "WRITE_CONTACTS": "Can modify contacts",
            "READ_CALL_LOG": "Can access call history",
            "WRITE_CALL_LOG": "Can modify call history",
            "SYSTEM_ALERT_WINDOW": "Can display overlay attacks",
            "BIND_ACCESSIBILITY_SERVICE": "Can automate UI interactions - severe risk",
            "REQUEST_INSTALL_PACKAGES": "Can install additional apps",
            "READ_PHONE_STATE": "Can access device identifiers",
            "PROCESS_OUTGOING_CALLS": "Can intercept outgoing calls",
            "CAMERA": "Can capture photos/video without indication",
            "RECORD_AUDIO": "Can record audio without indication",
            "ACCESS_FINE_LOCATION": "Can track precise location",
            "ACCESS_COARSE_LOCATION": "Can track approximate location",
            "BIND_NOTIFICATION_LISTENER_SERVICE": "Can read all notifications including OTPs",
            "BIND_VPN_SERVICE": "Can intercept network traffic",
        }
        return reasons.get(perm, "High-risk permission for financial apps")
    
    def _infer_category(self, app_metadata: AppMetadata) -> str:
        """Infer only broad categories needed to judge normal permission use."""
        identity = f"{app_metadata.package_name} {app_metadata.app_name}".lower()
        if any(marker in identity for marker in FINANCIAL_PACKAGE_MARKERS):
            return "financial"
        if any(marker in identity for marker in BROWSER_PACKAGE_MARKERS):
            return "browser"
        if any(marker in identity for marker in MESSAGING_PACKAGE_MARKERS):
            return "messaging"
        return "other"

    def _detect_combinations(self, permissions: List[str], app_category: str) -> List[Tuple[Set[str], str]]:
        """Detect high-risk permission combinations."""
        detected = []
        normalized_perms = {self._normalize_permission(p) for p in permissions}
        
        for combo_set, description in HIGH_RISK_COMBINATIONS:
            if combo_set.issubset(normalized_perms):
                # Ordinary category-appropriate data access is not a malicious
                # combination.  Exploit-enabling permissions (overlay,
                # accessibility, notification listener, installer, VPN) are
                # never suppressed.
                expected = CATEGORY_EXPECTED_PERMISSIONS.get(app_category, set())
                exploit_permissions = {
                    "SYSTEM_ALERT_WINDOW", "BIND_ACCESSIBILITY_SERVICE",
                    "BIND_NOTIFICATION_LISTENER_SERVICE", "REQUEST_INSTALL_PACKAGES",
                    "BIND_VPN_SERVICE", "PROCESS_OUTGOING_CALLS",
                }
                if not combo_set.intersection(exploit_permissions) and combo_set - {"INTERNET"} <= expected:
                    continue
                detected.append((combo_set, description))
        
        return detected
    
    def _calculate_risk_score(
        self,
        dangerous_count: int,
        dangerous_permissions: List[str],
        high_risk_combos: List[Tuple[Set[str], str]],
        permission_details: List[PermissionDetail],
        app_category: str,
    ) -> Tuple[int, List[str]]:
        """
        Calculate permission risk score (0-40) based on business rules.
        
        Dangerous permissions are context, not a score on their own.  Score
        only abusive combinations and exploit-enabling capabilities.
        """
        risk_flags = []
        score = 0
        
        normalized_dangerous = {self._normalize_permission(p) for p in dangerous_permissions}
        expected = CATEGORY_EXPECTED_PERMISSIONS.get(app_category, set())
        unexpected = normalized_dangerous - expected
        # Privileged capabilities are independently meaningful; consumer data
        # permissions are not.  This keeps unknown apps with overlay/accessibility
        # behaviour detectable without penalising legitimate UPI and browser apps.
        privileged = {
            "SYSTEM_ALERT_WINDOW", "BIND_ACCESSIBILITY_SERVICE",
            "BIND_NOTIFICATION_LISTENER_SERVICE", "REQUEST_INSTALL_PACKAGES",
            "BIND_VPN_SERVICE", "PROCESS_OUTGOING_CALLS",
        }
        privileged_present = unexpected.intersection(privileged)
        if privileged_present:
            perm_score = min(len(privileged_present) * 4, 12)
            score += perm_score
            risk_flags.append(f"Exploit-enabling permission(s): {sorted(privileged_present)} (+{perm_score} points)")
        
        # High-risk combination scoring (5 points each, max 15)
        combo_score = min(len(high_risk_combos) * 5, 15)
        if combo_score > 0:
            score += combo_score
            combo_descriptions = [desc for _, desc in high_risk_combos]
            risk_flags.append(f"{len(high_risk_combos)} high-risk combination(s): {combo_descriptions} (+{combo_score} points)")
        
        # Critical permissions bonus (Accessibility/Overlay)
        critical_perms = {"BIND_ACCESSIBILITY_SERVICE", "SYSTEM_ALERT_WINDOW"}
        if critical_perms.intersection(normalized_dangerous):
            score += 5
            risk_flags.append("Critical overlay/accessibility permissions present (+5 points)")
        
        # Cap at maximum 40
        score = min(score, 40)
        
        return score, risk_flags
    
    def _determine_risk_level(self, score: int) -> RiskLevel:
        """Map risk score to risk level."""
        if score >= 31:
            return RiskLevel.CRITICAL
        elif score >= 21:
            return RiskLevel.HIGH
        elif score >= 11:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW
