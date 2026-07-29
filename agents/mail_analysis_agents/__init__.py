"""
Mail Analysis Agent Package

This package is responsible for analyzing recent emails related to a
potential fraud incident. It retrieves emails from Gmail, performs
rule-based phishing checks, and uses an LLM to classify fraudulent
communications.

Modules:
    - agent
    - gmail_service
    - email_parser
    - phishing_detector
    - prompt
    - models
"""

from .agent import MailAnalysisAgent

__all__ = ["MailAnalysisAgent"]