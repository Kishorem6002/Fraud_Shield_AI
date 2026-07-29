"""Backward-compatible email parser facade.

The production parser lives in :mod:`tools.email_parser_tool`.  This facade
keeps the historic ``EmailParser`` import path while preventing independent
parsing rules from drifting away from the agent pipeline.
"""

from __future__ import annotations

from typing import Any

from .tools.email_parser_tool import EmailParserTool


class EmailParser(EmailParserTool):
    """Expose legacy derived fields on top of the canonical parser output."""

    SUSPICIOUS_KEYWORDS = (
        "verify", "verification", "kyc", "otp", "urgent", "immediately",
        "suspend", "blocked", "reward", "lottery", "claim", "click",
        "login", "password", "reset", "bank", "upi", "payment", "refund",
        "gift", "winner", "security", "authenticate", "expired", "expire",
        "limited", "confirm", "cvv", "pin",
    )

    def parse(self, email: dict[str, Any]) -> dict[str, Any]:
        """Parse an email using the canonical tool and legacy convenience keys."""
        parsed = super().parse(email)
        body = str(parsed["body"])
        subject = str(parsed["subject"])
        content = f"{subject}\n{body}".lower()
        keywords = sorted(
            {word for word in self.SUSPICIOUS_KEYWORDS if word in content}
        )
        parsed.update(
            {
                "sender_domain": self._sender_domain(str(parsed["sender"])),
                "otp_codes": parsed["otps"],
                "keywords": keywords,
                "url_count": len(parsed["urls"]),
                "domain_count": len(parsed["domains"]),
                "otp_count": len(parsed["otps"]),
                "bank_count": len(parsed["bank_names"]),
                "keyword_count": len(keywords),
                "body_length": len(body),
                "subject_length": len(subject),
                "is_html": "<html" in body.lower(),
                "has_attachment": bool(parsed["attachments"]),
            }
        )
        return parsed

    @staticmethod
    def _sender_domain(sender: str) -> str:
        if "@" not in sender:
            return ""
        return sender.rsplit("@", 1)[-1].rstrip("> ").lower()
