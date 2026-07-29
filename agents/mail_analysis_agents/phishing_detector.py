"""
phishing_detector.py

Rule-based phishing detector for FraudShield AI.
Produces structured evidence for the LLM.
"""

from typing import Dict


class PhishingDetector:

    SUSPICIOUS_TLDS = {
        ".xyz",
        ".top",
        ".click",
        ".shop",
        ".live",
        ".site",
        ".online",
        ".icu",
        ".buzz",
        ".ru",
        ".tk",
        ".cf"
    }

    FREE_EMAIL_PROVIDERS = {
        "gmail.com",
        "yahoo.com",
        "hotmail.com",
        "outlook.com",
        "proton.me",
        "protonmail.com"
    }

    TRUSTED_DOMAINS = {
        "sbi.co.in",
        "onlinesbi.sbi",
        "hdfcbank.com",
        "icicibank.com",
        "axisbank.com",
        "kotak.com",
        "canarabank.com",
        "indianbank.in",
        "bankofbaroda.in",
        "federalbank.co.in",
        "paytm.com",
        "phonepe.com",
        "google.com",
        "googlepay.com",
        "npci.org.in"
    }

    BANK_KEYWORDS = {
        "sbi",
        "hdfc",
        "icici",
        "axis",
        "kotak",
        "canara",
        "bank",
        "upi",
        "paytm",
        "phonepe"
    }

    def analyze(self, parsed_email: Dict) -> Dict:

        score = 0
        findings = []

        sender_domain = parsed_email.get("sender_domain", "").lower()

        body = parsed_email.get("body", "").lower()

        domains = parsed_email.get("domains", [])

        urls = parsed_email.get("urls", [])

        url_count = parsed_email.get("url_count", 0)

        keyword_count = parsed_email.get("keyword_count", 0)

        otp_count = parsed_email.get("otp_count", 0)

        has_attachment = parsed_email.get(
            "has_attachment",
            False
        )

        #####################################################
        # Sender Domain
        #####################################################

        if sender_domain:

            if sender_domain not in self.TRUSTED_DOMAINS:

                score += 15

                findings.append(
                    f"Unknown sender domain ({sender_domain})"
                )

        #####################################################
        # Free Mail pretending to be bank
        #####################################################

        if sender_domain in self.FREE_EMAIL_PROVIDERS:

            for keyword in self.BANK_KEYWORDS:

                if keyword in body:

                    score += 20

                    findings.append(
                        "Free email provider pretending to be bank"
                    )

                    break

        #####################################################
        # Look-alike domains
        #####################################################

        for domain in domains:

            for keyword in self.BANK_KEYWORDS:

                if keyword in domain:

                    if domain not in self.TRUSTED_DOMAINS:

                        score += 25

                        findings.append(
                            f"Look-alike banking domain ({domain})"
                        )

        #####################################################
        # Suspicious TLD
        #####################################################

        for domain in domains:

            for tld in self.SUSPICIOUS_TLDS:

                if domain.endswith(tld):

                    score += 20

                    findings.append(
                        f"Suspicious TLD ({tld})"
                    )

                    break

        #####################################################
        # Multiple URLs
        #####################################################

        if url_count >= 3:

            score += 10

            findings.append(
                "Multiple URLs found"
            )

        #####################################################
        # Urgency Language
        #####################################################

        urgency_words = [

            "urgent",

            "immediately",

            "blocked",

            "expire",

            "expired",

            "verify",

            "warning",

            "limited"

        ]

        found = [

            word

            for word in urgency_words

            if word in body

        ]

        if found:

            score += 15

            findings.append(
                "Urgency language detected"
            )

        #####################################################
        # KYC
        #####################################################

        if "kyc" in body:

            score += 20

            findings.append(
                "KYC verification request"
            )

        #####################################################
        # Credential Harvesting
        #####################################################

        credential_words = [

            "password",

            "login",

            "otp",

            "pin",

            "cvv",

            "sign in"

        ]

        found = [

            word

            for word in credential_words

            if word in body

        ]

        if found:

            score += 20

            findings.append(
                "Credential harvesting attempt"
            )

        #####################################################
        # OTP
        #####################################################

        if otp_count:

            score += 5

            findings.append(
                "OTP present"
            )

        #####################################################
        # Too many phishing keywords
        #####################################################

        if keyword_count >= 5:

            score += 10

            findings.append(
                "Large number of phishing keywords"
            )

        #####################################################
        # Attachment
        #####################################################

        if has_attachment:

            score += 5

            findings.append(
                "Email contains attachment"
            )

        #####################################################
        # Normalize
        #####################################################

        score = min(score, 100)

        #####################################################
        # Risk Level
        #####################################################

        if score >= 80:

            risk = "HIGH"

        elif score >= 50:

            risk = "MEDIUM"

        else:

            risk = "LOW"

        #####################################################
        # Fraud Type
        #####################################################

        fraud_type = "Unknown"

        if "kyc" in body:

            fraud_type = "KYC Scam"

        elif "otp" in body:

            fraud_type = "OTP Scam"

        elif "refund" in body:

            fraud_type = "Refund Scam"

        elif "lottery" in body:

            fraud_type = "Lottery Scam"

        #####################################################
        # Confidence
        #####################################################

        confidence = round(score / 100, 2)

        return {

            "rule_score": score,

            "risk_level": risk,

            "confidence": confidence,

            "fraud_type": fraud_type,

            "findings": findings

        }