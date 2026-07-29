"""
gmail_tool.py

Production Gmail Tool for FraudShield AI.

Responsibilities:
- Authenticate using Gmail OAuth
- Fetch Inbox and Spam
- Fetch ONLY emails from the last N hours
- Return raw Gmail messages

This tool performs NO parsing and NO AI analysis.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from services.gmail_service import GmailService


class GmailTool:
    """
    Gmail access layer.

    Responsible ONLY for fetching emails.
    """

    def __init__(
        self,
        gmail_service: Optional[GmailService] = None,
        service_factory: Callable[[], GmailService] | None = None,
    ) -> None:
        """Create the tool without performing OAuth during application import.

        ``GmailService`` authenticates in its constructor.  Deferring that work
        until a fetch is requested prevents an unused Mail Analysis Agent from
        opening a browser/login flow while the global agent registry imports.
        ``gmail_service`` and ``service_factory`` also make the tool testable.
        """
        self.gmail = gmail_service
        self._service_factory = service_factory or (lambda: GmailService(mode="read"))

    def _get_service(self) -> GmailService:
        if self.gmail is None:
            self.gmail = self._service_factory()
        return self.gmail

    def fetch_recent_emails(
        self,
        hours: int = 2,
    ) -> List[Dict]:
        """
        Fetch recent emails from Inbox + Spam.

        Args:
            hours:
                Time window in hours.

        Returns:
            List of raw Gmail email dictionaries.
        """

        if not isinstance(hours, int) or isinstance(hours, bool) or hours <= 0:
            raise ValueError("hours must be a positive integer.")

        emails = self._get_service().fetch_recent_inbox_and_spam(
            time_window_hours=hours,
        )

        if emails is None:
            return []

        return emails

    def fetch_last_two_hours(self) -> List[Dict]:
        """
        Convenience helper.
        """

        return self.fetch_recent_emails(hours=2)
