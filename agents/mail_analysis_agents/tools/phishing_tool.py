"""Weighted, deterministic phishing detection for parsed email messages."""

from __future__ import annotations

import ipaddress
import re
from typing import Dict, List
from urllib.parse import unquote, urlparse


class PhishingTool:
    """Score phishing indicators while minimizing legitimate-email false positives."""

    MAX_SCORE = 100
    TRUSTED_SENDER_REDUCTION = 15
    EXECUTABLE_ATTACHMENT_SCORE = 40
    ARCHIVE_ATTACHMENT_SCORE = 15
    SHORTENER_SCORE = 25
    SENDER_MISMATCH_SCORE = 25
    URL_AT_SCORE = 20
    IP_URL_SCORE = 30
    SUSPICIOUS_TLD_SCORE = 20
    PUNYCODE_SCORE = 20
    ENCODED_URL_SCORE = 10
    LONG_URL_SCORE = 8
    NESTED_DOMAIN_SCORE = 8
    CRYPTO_SCORE = 15
    GIFT_CARD_SCORE = 15
    CREDENTIAL_SCORE = 10
    FINANCIAL_FRAUD_SCORE = 12
    ACCOUNT_TAKEOVER_SCORE = 10
    LOTTERY_REWARD_SCORE = 12
    URGENCY_SCORE = 3
    OTP_SCORE = 5
    MULTIPLE_URL_SCORE = 5
    HIGH_RISK_THRESHOLD = 85
    PHISHING_THRESHOLD = 70
    SUSPICIOUS_THRESHOLD = 45
    POTENTIALLY_SUSPICIOUS_THRESHOLD = 25
    LONG_URL_LENGTH = 200
    EXCESSIVE_SUBDOMAIN_COUNT = 4

    TRUSTED_DOMAINS = {
        "google.com",
        "accounts.google.com",
        "gmail.com",
        "microsoft.com",
        "office.com",
        "github.com",
        "linkedin.com",
        "amazon.com",
        "aws.amazon.com",
        "canva.com",
        "engage.canva.com",
        "medium.com",
        "udemy.com",
        "students.udemy.com",
        "e.udemymail.com",
        "snapchat.com",
        "email.snapchat.com",
        "naukri.com",
        "ifttt.com",
        "substack.com",
    }

    SHORTENERS = {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "ow.ly",
        "rebrand.ly",
        "is.gd",
        "cutt.ly",
    }

    SUSPICIOUS_TLDS = {
        ".xyz",
        ".top",
        ".click",
        ".zip",
        ".ru",
    }

    EXECUTABLE_EXTENSIONS = {
        ".exe",
        ".scr",
        ".cmd",
        ".ps1",
        ".bat",
        ".vbs",
        ".js",
        ".msi",
    }

    ARCHIVE_EXTENSIONS = {".zip", ".rar", ".iso"}

    BRAND_DOMAINS = {
        "google": "google.com",
        "microsoft": "microsoft.com",
        "github": "github.com",
        "linkedin": "linkedin.com",
        "amazon": "amazon.com",
        "canva": "canva.com",
        "udemy": "udemy.com",
        "snapchat": "snapchat.com",
        "naukri": "naukri.com",
    }

    KEYWORD_RULES = (
        (
            CREDENTIAL_SCORE,
            "Credential harvesting language",
            (
                "enter your password",
                "confirm your password",
                "verify your password",
                "login to verify",
                "sign in to verify",
                "share your otp",
                "share your pin",
                "share your cvv",
            ),
        ),
        (
            FINANCIAL_FRAUD_SCORE,
            "Financial fraud language",
            (
                "kyc update required",
                "account will be blocked",
                "refund pending",
                "upi payment failed",
                "scan qr code",
            ),
        ),
        (
            CRYPTO_SCORE,
            "Crypto scam language",
            (
                "guaranteed crypto returns",
                "double your crypto",
                "bitcoin giveaway",
                "crypto investment",
            ),
        ),
        (
            GIFT_CARD_SCORE,
            "Gift-card payment request",
            ("gift card payment", "buy gift cards", "gift card code"),
        ),
        (
            ACCOUNT_TAKEOVER_SCORE,
            "Account takeover language",
            ("unusual sign-in", "security alert", "account compromised"),
        ),
        (
            LOTTERY_REWARD_SCORE,
            "Lottery or reward scam language",
            ("you won a lottery", "claim your prize", "claim reward now"),
        ),
        (
            URGENCY_SCORE,
            "Urgency language",
            ("urgent action required", "within 24 hours", "immediately"),
        ),
    )

    EMAIL_DOMAIN_PATTERN = re.compile(r"@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")

    def analyze(self, email: Dict) -> Dict:
        """Analyze a parsed email and return a stable phishing assessment.

        Args:
            email: Parsed email data from ``EmailParserTool``.

        Returns:
            Rule score, confidence, fraud type, and supporting findings.
        """
        if not isinstance(email, dict):
            raise TypeError("email must be a dictionary.")

        score = 0
        findings: List[str] = []
        sender = str(email.get("sender", ""))
        sender_domain = self._sender_domain(sender)
        body = str(email.get("body", ""))
        subject = str(email.get("subject", ""))
        content = f"{subject}\n{body}".lower()
        urls = self._string_values(email.get("urls", []))

        score += self._score_sender_mismatch(sender, sender_domain, findings)
        score += self._score_urls(urls, findings)
        score += self._score_attachments(email.get("attachments", []), findings)
        score += self._score_keywords(content, findings)

        if email.get("otps") and score > 0:
            score += self.OTP_SCORE
            findings.append("OTP combined with other phishing indicators")

        if len(urls) >= 3 and not self._is_trusted_domain(sender_domain):
            score += self.MULTIPLE_URL_SCORE
            findings.append("Multiple URLs from an untrusted sender")

        if self._is_trusted_domain(sender_domain):
            score = max(0, score - self.TRUSTED_SENDER_REDUCTION)
            if score == 0:
                findings = []

        score = min(max(score, 0), self.MAX_SCORE)
        return {
            "rule_score": score,
            "confidence": round(score / self.MAX_SCORE, 2),
            "fraud_type": self._fraud_type(score),
            "findings": findings,
        }

    def _score_sender_mismatch(
        self,
        sender: str,
        sender_domain: str,
        findings: List[str],
    ) -> int:
        """Detect a known brand name paired with an unrelated sender domain."""
        display_name = sender.split("<", maxsplit=1)[0].lower()
        for brand, expected_domain in self.BRAND_DOMAINS.items():
            if brand in display_name and not self._domain_matches(
                sender_domain,
                expected_domain,
            ):
                findings.append(
                    f"Brand/domain mismatch: {brand} sender uses {sender_domain}"
                )
                return self.SENDER_MISMATCH_SCORE
        return 0

    def _score_urls(self, urls: List[str], findings: List[str]) -> int:
        """Score only structural URL indicators with a strong phishing signal."""
        score = 0
        for url in urls:
            parsed = urlparse(url)
            domain = parsed.hostname.lower() if parsed.hostname else ""
            decoded_url = unquote(url)

            if domain in self.SHORTENERS:
                score += self.SHORTENER_SCORE
                findings.append(f"Shortened URL detected ({domain})")
            if "@" in parsed.netloc:
                score += self.URL_AT_SCORE
                findings.append("URL contains @ symbol")
            if self._is_ip_address(domain):
                score += self.IP_URL_SCORE
                findings.append("URL uses an IP address")
            if any(domain.endswith(tld) for tld in self.SUSPICIOUS_TLDS):
                score += self.SUSPICIOUS_TLD_SCORE
                findings.append(f"Suspicious URL TLD ({domain})")
            if "xn--" in domain:
                score += self.PUNYCODE_SCORE
                findings.append("Punycode URL domain detected")
            if len(domain.split(".")) > self.EXCESSIVE_SUBDOMAIN_COUNT:
                score += self.NESTED_DOMAIN_SCORE
                findings.append("Excessively nested URL domain")
            if decoded_url != url:
                score += self.ENCODED_URL_SCORE
                findings.append("Encoded URL detected")
            if len(url) > self.LONG_URL_LENGTH:
                score += self.LONG_URL_SCORE
                findings.append("Unusually long URL detected")
        return score

    def _score_attachments(self, attachments: object, findings: List[str]) -> int:
        """Score dangerous attachment types without penalizing normal files."""
        score = 0
        if not isinstance(attachments, list):
            return score

        for attachment in attachments:
            if not isinstance(attachment, dict):
                continue
            filename = str(attachment.get("filename", "")).lower()
            if filename.endswith(tuple(self.EXECUTABLE_EXTENSIONS)):
                score += self.EXECUTABLE_ATTACHMENT_SCORE
                findings.append(f"Executable attachment: {filename}")
            elif filename.endswith(tuple(self.ARCHIVE_EXTENSIONS)):
                score += self.ARCHIVE_ATTACHMENT_SCORE
                findings.append(f"Archive attachment: {filename}")
        return score

    def _score_keywords(self, content: str, findings: List[str]) -> int:
        """Apply weighted scam-language checks, avoiding generic marketing text."""
        score = 0
        for weight, finding, phrases in self.KEYWORD_RULES:
            if any(phrase in content for phrase in phrases):
                score += weight
                findings.append(finding)
        return score

    def _fraud_type(self, score: int) -> str:
        """Map a normalized score to the public fraud-type contract."""
        if score >= self.HIGH_RISK_THRESHOLD:
            return "High Risk Phishing"
        if score >= self.PHISHING_THRESHOLD:
            return "Phishing"
        if score >= self.SUSPICIOUS_THRESHOLD:
            return "Suspicious"
        if score >= self.POTENTIALLY_SUSPICIOUS_THRESHOLD:
            return "Potentially Suspicious"
        return "Legitimate"

    def _is_trusted_domain(self, domain: str) -> bool:
        """Return whether a domain is trusted, including trusted subdomains."""
        return any(
            self._domain_matches(domain, trusted)
            for trusted in self.TRUSTED_DOMAINS
        )

    @staticmethod
    def _domain_matches(domain: str, trusted_domain: str) -> bool:
        """Return whether a domain is equal to or a subdomain of another."""
        return domain == trusted_domain or domain.endswith(f".{trusted_domain}")

    @staticmethod
    def _is_ip_address(domain: str) -> bool:
        """Return whether a URL hostname is an IPv4 or IPv6 address."""
        try:
            ipaddress.ip_address(domain)
            return True
        except ValueError:
            return False

    @classmethod
    def _sender_domain(cls, sender: str) -> str:
        """Extract and normalize the email domain from a sender value."""
        match = cls.EMAIL_DOMAIN_PATTERN.search(sender)
        return match.group(1).lower() if match else ""

    @staticmethod
    def _string_values(value: object) -> List[str]:
        """Return a sanitized list of string values."""
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, str)]
