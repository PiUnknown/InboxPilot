# app/agents/fetcher.py

import os
import base64
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']


def gmail_authenticate():
    """Authenticate and return Gmail API service."""
    creds = None
    token_path = "token.json"

    # Load existing token if exists
    if os.path.exists(token_path):
        try:
            creds = Credentials.from_authorized_user_file(token_path, SCOPES)
        except Exception:
            creds = None

    # If no valid creds, authenticate
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            'credentials.json', SCOPES
        )
        creds = flow.run_local_server(port=0)

        # Save token for next time
        with open(token_path, "w") as f:
            f.write(creds.to_json())

    return creds


def fetch_unread_from_gmail(limit=20):
    """Fetch unread emails from Gmail."""
    creds = gmail_authenticate()
    service = build('gmail', 'v1', credentials=creds)

    # Search query: unread emails
    result = service.users().messages().list(
        userId='me', q='is:unread', maxResults=limit
    ).execute()

    messages = result.get('messages', [])
    emails = []

    for msg in messages:
        msg_id = msg["id"]

        full_msg = service.users().messages().get(
            userId='me', id=msg_id, format='full'
        ).execute()

        payload = full_msg.get("payload", {})
        headers = payload.get("headers", [])

        # extract subject
        subject = ""
        for h in headers:
            if h["name"].lower() == "subject":
                subject = h["value"]

        # extract body
        body = ""
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    data = part["body"].get("data")
                    if data:
                        body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
                        break
        else:
            data = payload.get("body", {}).get("data")
            if data:
                body = base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")

        emails.append({
            "id": msg_id,
            "subject": subject,
            "body": body
        })

    return emails


# fallback for development mode (local folder)
def fetch_from_folder(folder="sample_emails", limit=20):
    if not os.path.exists(folder):
        return []

    files = sorted(os.listdir(folder))[:limit]
    results = []

    for f in files:
        path = os.path.join(folder, f)
        with open(path, "r", encoding="utf-8") as fh:
            results.append({
                "id": f,
                "subject": f.replace(".txt", ""),
                "body": fh.read()
            })

    return results
