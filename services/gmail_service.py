from pathlib import Path
from typing import Dict, List, Optional

import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


class GmailService:
    """
    Unified Gmail Service

    mode="send"
        -> Alert Agent
        -> credentials.json
        -> token.json

    mode="read"
        -> Mail Analysis Agent
        -> mani_credentials.json
        -> mani_token.json
    """

    SEND_SCOPES = [
        "https://mail.google.com/"
    ]

    READ_SCOPES = [
        "https://www.googleapis.com/auth/gmail.readonly"
    ]

    def __init__(self, mode: str = "send"):

        root = Path(__file__).resolve().parents[1]

        if mode == "send":

            self.credentials_file = (
                root /
                "agents" /
                "alert_agent" /
                "credentials.json"
            )

            self.token_file = (
                root /
                "agents" /
                "alert_agent" /
                "token.json"
            )

            self.scopes = self.SEND_SCOPES

        elif mode == "read":

            self.credentials_file = (
                root /
                "agents" /
                "mail_analysis_agents" /
                "mani_credentials.json"
            )

            self.token_file = (
                root /
                "agents" /
                "mail_analysis_agents" /
                "mani_token.json"
            )

            self.scopes = self.READ_SCOPES

        else:

            raise ValueError(
                "mode must be 'send' or 'read'"
            )

        self.service = self._authenticate()

    #########################################################
    # Authentication
    #########################################################

    def _authenticate(self):

        creds = None

        if self.token_file.exists():
            print(f"[GmailService] Loading token from: {self.token_file}")
            creds = Credentials.from_authorized_user_file(
                str(self.token_file),
                self.scopes
            )
        else:
            print(f"[GmailService] No token file found at: {self.token_file}")

        if creds and creds.expired and creds.refresh_token:
            print("[GmailService] Token expired — refreshing...")
            creds.refresh(Request())
            self.token_file.write_text(creds.to_json())
            print("[GmailService] Token refreshed and saved.")

        elif creds and creds.expired and not creds.refresh_token:
            # Token is expired with no refresh_token — must re-authenticate.
            print("[GmailService] Token expired with no refresh_token — re-authenticating.")
            creds = None

        if not creds or not creds.valid:
            print(f"[GmailService] Launching OAuth flow. credentials: {self.credentials_file}")
            if not self.credentials_file.exists():
                raise FileNotFoundError(
                    f"[GmailService] credentials.json not found: {self.credentials_file}"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.credentials_file),
                self.scopes
            )
            creds = flow.run_local_server(port=0)
            self.token_file.write_text(creds.to_json())
            print(f"[GmailService] New token saved to: {self.token_file}")

        print("[GmailService] Authentication successful.")
        return build(
            "gmail",
            "v1",
            credentials=creds,
            cache_discovery=False
        )

    #########################################################
    # Send Email
    #########################################################

    def send(self, parameters: Dict) -> bool:

        recipient = parameters.get("email", "")
        subject = parameters.get("subject", "")
        body = parameters.get("body", "")

        print("\n[GmailService] Preparing to send email")
        print(f"  Recipient : {recipient}")
        print(f"  Subject   : {subject}")
        print(f"  Body size : {len(body)} chars")

        if not recipient:
            print("[GmailService] ❌ Send aborted — recipient email is empty.")
            return False

        try:
            message = MIMEText(body)
            message["to"] = recipient
            message["subject"] = subject

            raw = base64.urlsafe_b64encode(
                message.as_bytes()
            ).decode()

            api_response = self.service.users().messages().send(
                userId="me",
                body={"raw": raw}
            ).execute()

            message_id = api_response.get("id", "unknown")
            print(f"[GmailService] ✅ Email sent successfully.")
            print(f"  Gmail Message ID : {message_id}")
            print(f"  Recipient        : {recipient}")

            return True

        except Exception as e:
            print(f"[GmailService] ❌ Send failed.")
            print(f"  Recipient : {recipient}")
            print(f"  Reason    : {e}")
            return False

    #########################################################
    # Search Emails
    #########################################################

    def search_emails(
        self,
        query: str,
        max_results: int = 10
    ) -> List[Dict]:

        results = self.service.users().messages().list(

            userId="me",

            q=query,

            maxResults=max_results

        ).execute()

        emails = []

        for message in results.get("messages", []):

            email = self.get_email(message["id"])

            if email:

                emails.append(email)

        return emails

    #########################################################
    # Fetch Inbox + Spam
    #########################################################

    def fetch_recent_inbox_and_spam(
        self,
        time_window_hours: int = 24,
        max_results: int = 50
    ) -> List[Dict]:

        days = max(1, (time_window_hours + 23) // 24)

        query = f"newer_than:{days}d"

        emails = []

        seen = set()

        for mailbox in ["in:inbox", "in:spam"]:

            for email in self.search_emails(

                query=f"{mailbox} {query}",

                max_results=max_results

            ):

                if email["id"] in seen:

                    continue

                seen.add(email["id"])

                emails.append(email)

        return emails

    #########################################################
    # Get Email
    #########################################################

    def get_email(
        self,
        message_id: str
    ) -> Optional[Dict]:

        try:

            message = self.service.users().messages().get(

                userId="me",

                id=message_id,

                format="full"

            ).execute()

            headers = message["payload"].get(
                "headers",
                []
            )

            sender = ""
            subject = ""
            received = ""

            for header in headers:

                if header["name"] == "From":
                    sender = header["value"]

                elif header["name"] == "Subject":
                    subject = header["value"]

                elif header["name"] == "Date":
                    received = header["value"]

            body = self.extract_body(message["payload"])

            return {

                "id": message_id,

                "sender": sender,

                "subject": subject,

                "body": body,

                "received_at": received

            }

        except Exception as e:

            print(f"❌ Gmail Read Error: {e}")

            return None

    #########################################################
    # Extract Body
    #########################################################

    def extract_body(
        self,
        payload: Dict
    ) -> str:

        if "parts" in payload:

            for part in payload["parts"]:

                if part.get("mimeType") == "text/plain":

                    data = part["body"].get("data")

                    if data:

                        return base64.urlsafe_b64decode(

                            data

                        ).decode(

                            "utf-8",

                            errors="ignore"

                        )

            for part in payload["parts"]:

                if part.get("mimeType") == "text/html":

                    data = part["body"].get("data")

                    if data:

                        return base64.urlsafe_b64decode(

                            data

                        ).decode(

                            "utf-8",

                            errors="ignore"

                        )

        else:

            data = payload["body"].get("data")

            if data:

                return base64.urlsafe_b64decode(

                    data

                ).decode(

                    "utf-8",

                    errors="ignore"

                )

        return ""