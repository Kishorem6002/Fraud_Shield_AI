from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

flow = InstalledAppFlow.from_client_secrets_file(
    "mani_credentials.json",
    SCOPES
)

creds = flow.run_local_server(port=0)

with open("mani_token.json", "w") as token:
    token.write(creds.to_json())

print("✅ mani_token.json generated successfully!")