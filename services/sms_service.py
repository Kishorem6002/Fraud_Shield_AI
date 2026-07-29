import os

from dotenv import load_dotenv
from twilio.rest import Client

load_dotenv()


class SMSService:

    def __init__(self):

        self.client = Client(
            os.getenv("TWILIO_ACCOUNT_SID"),
            os.getenv("TWILIO_AUTH_TOKEN")
        )

        self.from_number = os.getenv("TWILIO_PHONE_NUMBER")

    def send(self, parameters: dict):

        try:

            phone = parameters["phone"]
            message = parameters["message"]

            sms = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=phone
            )

            return {
                "success": True,
                "message_sid": sms.sid,
                "recipient": phone
            }

        except Exception as e:

            return {
                "success": False,
                "error": str(e)
            }