"""
email_parser_tool.py

Parses raw Gmail messages into structured information for the
Mail Analysis Agent.

Responsibilities:
- Extract sender
- Extract recipient
- Extract subject
- Extract body
- Extract URLs
- Extract email domains
- Extract attachments
- Extract OTPs
- Detect bank names

This tool performs NO AI analysis.
"""

from __future__ import annotations

import base64
import re
from typing import Dict, List
from urllib.parse import urlparse


class EmailParserTool:

    URL_REGEX = re.compile(
        r"(https?://[^\s]+)",
        re.IGNORECASE,
    )

    OTP_REGEX = re.compile(
        r"\b\d{4,8}\b"
    )

    BANKS = [
        "SBI",
        "HDFC",
        "ICICI",
        "Axis Bank",
        "Canara Bank",
        "Indian Bank",
        "Punjab National Bank",
        "Kotak",
        "IDFC",
        "Paytm",
        "PhonePe",
        "Google Pay",
        "UPI",
        "RBI",
    ]

    # -------------------------------------------------------

    def parse(self, email: Dict) -> Dict:
        """
        Convert a Gmail message into structured data.
        """

        if not isinstance(email, dict):
            raise TypeError("email must be a dictionary.")

        headers = self._headers(email)

        sender = email.get("sender") or headers.get("from", "")
        recipient = email.get("recipient") or headers.get("to", "")
        subject = email.get("subject") or headers.get("subject", "")
        date = email.get("received_at") or headers.get("date", "")

        body = str(email.get("body") or self._extract_body(email))

        urls = self.extract_urls(body)
        domains = self.extract_domains(urls)
        otps = self.extract_otps(body)
        attachments = self.extract_attachments(email)
        banks = self.detect_banks(body + " " + subject)

        return {
            "message_id": str(email.get("id", "")),
            "thread_id": str(email.get("threadId", "")),
            "sender": sender,
            "recipient": recipient,
            "subject": subject,
            "date": date,
            "body": body,
            "urls": urls,
            "domains": domains,
            "attachments": attachments,
            "otps": otps,
            "bank_names": banks,
        }

    # -------------------------------------------------------

    def _headers(self, email: Dict) -> Dict:

        payload = email.get("payload", {})
        headers = payload.get("headers", []) if isinstance(payload, dict) else []

        return {
            str(header.get("name", "")).lower(): str(header.get("value", ""))
            for header in headers
            if isinstance(header, dict)
        }

    # -------------------------------------------------------

    def _extract_body(self, email: Dict) -> str:

        payload = email.get("payload", {})
        if not isinstance(payload, dict):
            return ""

        # Plain text

        if payload.get("body", {}).get("data"):

            return self._decode(
                payload["body"]["data"]
            )

        # Multipart

        for part in self._parts(payload):
            if part.get("mimeType") == "text/plain":
                data = part.get("body", {}).get("data")
                if data:
                    return self._decode(data)

        return ""

    # -------------------------------------------------------

    @staticmethod
    def _decode(data: str) -> str:

        try:

            padded = data + "=" * (-len(data) % 4)
            decoded = base64.urlsafe_b64decode(padded.encode())

            return decoded.decode(
                "utf-8",
                errors="ignore",
            )

        except Exception:

            return ""

    @staticmethod
    def _parts(payload: Dict) -> List[Dict]:
        """Flatten Gmail multipart payloads, including nested alternatives."""
        parts: List[Dict] = []
        if not isinstance(payload, dict):
            return parts
        for part in payload.get("parts", []) or []:
            if not isinstance(part, dict):
                continue
            parts.append(part)
            parts.extend(EmailParserTool._parts(part))
        return parts

    # -------------------------------------------------------

    def extract_urls(
        self,
        text: str,
    ) -> List[str]:

        return sorted(
            {url.rstrip(".,;:!?)]}\"'") for url in self.URL_REGEX.findall(text)}
        )

    # -------------------------------------------------------

    def extract_domains(
        self,
        urls: List[str],
    ) -> List[str]:

        domains = []

        for url in urls:

            try:

                domains.append(
                    urlparse(url).netloc.lower()
                )

            except Exception:
                pass

        return sorted(set(domains))

    # -------------------------------------------------------

    def extract_otps(
        self,
        text: str,
    ) -> List[str]:

        return sorted(set(self.OTP_REGEX.findall(text)))

    # -------------------------------------------------------

    def detect_banks(
        self,
        text: str,
    ) -> List[str]:

        found = []

        text = text.lower()

        for bank in self.BANKS:

            if bank.lower() in text:

                found.append(bank)

        return found

    # -------------------------------------------------------

    def extract_attachments(
        self,
        email: Dict,
    ) -> List[Dict]:

        attachments = []

        for part in self._parts(email.get("payload", {})):

            filename = part.get("filename")

            if filename:

                attachments.append(
                    {
                        "filename": filename,
                        "mime_type": part.get("mimeType"),
                    }
                )

        return attachments
