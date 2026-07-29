"""
email_parser.py

Parses Gmail messages into structured information for the
Mail Analysis Agent.

Responsibilities
----------------
- Clean email text
- Extract sender domain
- Extract URLs
- Extract URL domains
- Extract OTPs
- Detect bank names
- Detect suspicious keywords
- Generate structured email metadata
"""

import re
from urllib.parse import urlparse
from typing import Dict, List


class EmailParser:

    BANKS = [
        "SBI",
        "HDFC",
        "ICICI",
        "Axis",
        "Kotak",
        "Canara",
        "Indian Bank",
        "Punjab National Bank",
        "Bank of Baroda",
        "Federal Bank",
        "IDFC",
        "Paytm",
        "PhonePe",
        "Google Pay",
        "UPI"
    ]

    SUSPICIOUS_KEYWORDS = [

        "verify",
        "verification",
        "kyc",
        "otp",
        "urgent",
        "immediately",
        "suspend",
        "blocked",
        "reward",
        "lottery",
        "claim",
        "click",
        "login",
        "password",
        "reset",
        "bank",
        "upi",
        "payment",
        "refund",
        "gift",
        "winner",
        "security",
        "authenticate",
        "expired",
        "expire",
        "limited",
        "confirm",
        "cvv",
        "pin"

    ]

    URL_PATTERN = re.compile(
        r"(https?://[^\s<>\"']+)"
    )

    OTP_PATTERN = re.compile(
        r"\b\d{4,6}\b"
    )

    EMAIL_PATTERN = re.compile(
        r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})"
    )

    ############################################################
    # Main Parser
    ############################################################

    def parse(self, email: Dict) -> Dict:

        sender = email.get("sender", "")
        subject = email.get("subject", "")
        body = self.clean_text(email.get("body", ""))

        urls = self.extract_urls(body)
        domains = self.extract_domains(body)

        otp_codes = self.extract_otps(body)

        bank_names = self.extract_banks(body)

        keywords = list(set(

            self.extract_keywords(body)

            +

            self.extract_keywords(subject)

        ))

        return {

            "sender": sender,

            "sender_domain": self.extract_sender_domain(sender),

            "subject": subject,

            "body": body,

            "urls": urls,

            "domains": domains,

            "otp_codes": otp_codes,

            "bank_names": bank_names,

            "keywords": keywords,

            "url_count": len(urls),

            "domain_count": len(domains),

            "otp_count": len(otp_codes),

            "bank_count": len(bank_names),

            "keyword_count": len(keywords),

            "body_length": len(body),

            "subject_length": len(subject),

            "is_html": "<html" in body.lower(),

            "has_attachment": email.get(
                "has_attachment",
                False
            )

        }

    ############################################################
    # Clean Text
    ############################################################

    def clean_text(self, text: str) -> str:

        text = text.replace("\r", " ")

        text = text.replace("\n", " ")

        text = re.sub(
            r"\s+",
            " ",
            text
        )

        return text.strip()

    ############################################################
    # Sender Domain
    ############################################################

    def extract_sender_domain(
        self,
        sender: str
    ) -> str:

        match = self.EMAIL_PATTERN.search(sender)

        if match:

            return match.group(1).lower()

        return ""

    ############################################################
    # URLs
    ############################################################

    def extract_urls(
        self,
        text: str
    ) -> List[str]:

        return list(set(

            self.URL_PATTERN.findall(text)

        ))

    ############################################################
    # URL Domains
    ############################################################

    def extract_domains(
        self,
        text: str
    ) -> List[str]:

        domains = []

        for url in self.extract_urls(text):

            try:

                domains.append(

                    urlparse(url).netloc.lower()

                )

            except Exception:

                pass

        return list(set(domains))

    ############################################################
    # OTP
    ############################################################

    def extract_otps(
        self,
        text: str
    ) -> List[str]:

        return list(set(

            self.OTP_PATTERN.findall(text)

        ))

    ############################################################
    # Banks
    ############################################################

    def extract_banks(
        self,
        text: str
    ) -> List[str]:

        lower = text.lower()

        found = []

        for bank in self.BANKS:

            if bank.lower() in lower:

                found.append(bank)

        return list(set(found))

    ############################################################
    # Keywords
    ############################################################

    def extract_keywords(
        self,
        text: str
    ) -> List[str]:

        lower = text.lower()

        found = []

        for keyword in self.SUSPICIOUS_KEYWORDS:

            if keyword in lower:

                found.append(keyword)

        return list(set(found))