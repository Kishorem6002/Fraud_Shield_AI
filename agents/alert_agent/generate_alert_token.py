"""
generate_alert_token.py

Generates token.json for the Alert Agent.

Folder structure:

agents/
└── alert_agent/
    ├── credentials.json
    ├── generate_alert_token.py
    └── token.json   (generated)

Run:

python -m agents.alert_agent.generate_alert_token
"""

from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

# ==========================================================
# FULL GMAIL ACCESS
# ==========================================================

SCOPES = [
    "https://mail.google.com/"
]

# ==========================================================
# FILE PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent

CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"


def main():

    print("=" * 60)
    print("Generating Alert Agent OAuth Token")
    print("=" * 60)

    if not CREDENTIALS_FILE.exists():
        print(f"\n❌ credentials.json not found!")
        print(f"Expected location:\n{CREDENTIALS_FILE}")
        return

    print(f"\nUsing credentials:\n{CREDENTIALS_FILE}")

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CREDENTIALS_FILE),
        SCOPES
    )

    creds = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent"
    )

    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    print("\n" + "=" * 60)
    print("✅ token.json generated successfully!")
    print("=" * 60)
    print(f"Credentials : {CREDENTIALS_FILE}")
    print(f"Token       : {TOKEN_FILE}")
    print("Scope       : https://mail.google.com/")
    print("=" * 60)


if __name__ == "__main__":
    main()