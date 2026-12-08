"""
One-time setup: run this ON YOUR OWN COMPUTER (not on Streamlit Cloud).

It signs in to your Google account in the browser, creates a
"Customer ID Photos" folder in your Drive, and prints the values to paste
into your Streamlit secrets.

Before running:
  1. Google Cloud Console (same project as your service account):
     - APIs & Services > Library: enable "Google Drive API"
     - APIs & Services > OAuth consent screen: User type "External",
       fill in app name + your email, add scope ".../auth/drive.file",
       then click "PUBLISH APP" (In production).
       (If you leave it in "Testing", the login expires every 7 days.)
     - APIs & Services > Credentials > Create credentials >
       OAuth client ID > Application type "Desktop app".
       Download the JSON and save it next to this script as client_secret.json
  2. pip install google-auth-oauthlib google-api-python-client
  3. python get_drive_token.py

Do NOT commit client_secret.json to GitHub.
"""

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
FOLDER_NAME = "Customer ID Photos"

flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
# prompt="consent" + offline access makes sure Google returns a refresh token
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")

drive = build("drive", "v3", credentials=creds)

# The app can only write to folders it created itself (drive.file scope),
# so the folder is created here rather than by hand.
folder = drive.files().create(
    body={"name": FOLDER_NAME, "mimeType": "application/vnd.google-apps.folder"},
    fields="id, webViewLink",
).execute()

print("\nDone. Folder created:", folder["webViewLink"])
print("\nPaste this into your Streamlit secrets (Settings > Secrets):\n")
print("[google_drive_oauth]")
print(f'client_id = "{creds.client_id}"')
print(f'client_secret = "{creds.client_secret}"')
print(f'refresh_token = "{creds.refresh_token}"')
print(f'folder_id = "{folder["id"]}"')
