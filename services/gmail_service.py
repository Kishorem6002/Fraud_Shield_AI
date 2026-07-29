from pathlib import Path
from typing import Dict, List, Optional

import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


class GmailService:

    SCOPES = [
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.readonly"
    ]

    def __init__(
        self,
        credentials_file: str = "credentials.json",
        token_file: str = "token.json"
    ):

        self.credentials_file = credentials_file
        self.token_file = token_file

        self.service = self._authenticate()

    ############################################################
    # Authentication
    ############################################################

    def _authenticate(self):

        root = Path(__file__).resolve().parents[1]

        credentials_path = root / self.credentials_file
        token_path = root / self.token_file

        creds = None

        if token_path.exists():

            creds = Credentials.from_authorized_user_file(
                token_path,
                self.SCOPES
            )

        if creds and creds.expired and creds.refresh_token:

            creds.refresh(Request())

            token_path.write_text(creds.to_json())

        elif not creds or not creds.valid:

            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path,
                self.SCOPES
            )

            creds = flow.run_local_server(port=0)

            token_path.write_text(creds.to_json())

        return build(
            "gmail",
            "v1",
            credentials=creds,
            cache_discovery=False
        )

    ############################################################
    # Send Email
    ############################################################

    def send(self, parameters: Dict) -> bool:

        try:

            message = MIMEText(parameters["body"])

            message["to"] = parameters["email"]
            message["subject"] = parameters["subject"]

            raw = base64.urlsafe_b64encode(
                message.as_bytes()
            ).decode()

            self.service.users().messages().send(

                userId="me",

                body={
                    "raw": raw
                }

            ).execute()

            print(f"✅ Email sent to {parameters['email']}")

            return True

        except Exception as e:

            print(f"❌ Gmail Send Error: {e}")

            return False

    ############################################################
    # Fetch Recent Emails
    ############################################################

    def fetch_recent_emails(

        self,

        query: str = "newer_than:2d",

        max_results: int = 10

    ) -> List[Dict]:

        results = self.service.users().messages().list(

            userId="me",

            q=query,

            maxResults=max_results

        ).execute()

        messages = results.get("messages", [])

        emails = []

        for message in messages:

            email = self.get_email(message["id"])

            if email:

                emails.append(email)

        return emails

    ############################################################
    # Search Emails
    ############################################################

    def search_emails(

        self,

        query: str,

        max_results: int = 10

    ) -> List[Dict]:

        return self.fetch_recent_emails(

            query=query,

            max_results=max_results

        )

    ############################################################
    # Get Email
    ############################################################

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

            headers = message["payload"].get("headers", [])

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

    ############################################################
    # Extract Email Body
    ############################################################

    def extract_body(

        self,

        payload: Dict

    ) -> str:

        if "parts" in payload:

            for part in payload["parts"]:

                mime = part.get("mimeType")

                if mime == "text/plain":

                    data = part["body"].get("data")

                    if data:

                        return base64.urlsafe_b64decode(

                            data

                        ).decode(

                            "utf-8",

                            errors="ignore"

                        )

            for part in payload["parts"]:

                mime = part.get("mimeType")

                if mime == "text/html":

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