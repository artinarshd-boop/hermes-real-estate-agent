import os
import os.path
import base64
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
from google import genai
from google.genai import types

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Load the environment variables from your .env file
load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

def get_gmail_service():
    """Shows basic usage of the Gmail API.
    Loads credentials from the GMAIL_TOKEN_JSON environment variable
    if available, otherwise falls back to a local token.json file.
    """
    creds = None
    
    # 1. First, check if GMAIL_TOKEN_JSON is provided as an environment variable (for Cloud Run/secrets)
    token_env = os.getenv("GMAIL_TOKEN_JSON")
    if token_env:
        try:
            token_data = json.loads(token_env)
            creds = Credentials.from_authorized_user_info(token_data, SCOPES)
            print("Loaded Gmail credentials from GMAIL_TOKEN_JSON environment variable.")
        except Exception as e:
            print(f"Error loading GMAIL_TOKEN_JSON from env: {e}")
            
    # 2. Fall back to local token.json file if env var is not set
    if not creds and os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        print("Loaded Gmail credentials from local token.json file.")
        
    # 3. Handle token refresh or initial OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                print("Refreshed expired Gmail credentials.")
            except Exception as e:
                raise RuntimeError(
                    "Gmail credentials expired and refresh failed. Please run "
                    "the application locally to re-authenticate and obtain a new token."
                ) from e
        else:
            # If no credentials exist, attempt interactive login only if running locally
            if os.path.exists("credentials.json"):
                flow = InstalledAppFlow.from_client_secrets_file(
                    "credentials.json", SCOPES
                )
                creds = flow.run_local_server(port=8080)
                with open("token.json", "w") as token:
                    token.write(creds.to_json())
                print("Generated new token.json successfully via local OAuth flow.")
            else:
                raise FileNotFoundError(
                    "No valid Gmail credentials found. In local development, ensure "
                    "credentials.json is present. In production, configure the GMAIL_TOKEN_JSON "
                    "environment variable with the contents of your token.json."
                )

    return build("gmail", "v1", credentials=creds)

def list_recent_messages(service):
    yesterday_date = (datetime.now() - timedelta(days=1)).strftime('%Y/%m/%d')
    search_query = f"label:INBOX is:unread after:{yesterday_date} (subject:newsletter OR subject:real estate)"
    
    print(f"Searching Gmail with query: {search_query}\n")

    results = (
        service.users()
        .messages()
        .list(userId="me", maxResults=10, q=search_query) 
        .execute()
    )
    messages = results.get("messages", [])
    
    compiled_emails = []
    
    # 1. We removed the "return" statement here so the code keeps going!
    if not messages:
        print("No new matching newsletters found. Proceeding to live web search...\n")
        all_compiled_emails_string = "[NO NEW EMAILS TODAY]"
    else:
        print(f"Found {len(messages)} New Newsletters. Compiling...\n")
        print("-" * 50)
        
        for message in messages:
            msg = (
                service.users()
                .messages()
                .get(userId="me", id=message["id"], format="full")
                .execute()
            )
            
            payload = msg.get("payload", {})
            headers = payload.get("headers", [])
            
            subject = "No Subject"
            sender = "Unknown Sender"
            
            for header in headers:
                if header["name"].lower() == "subject":
                    subject = header["value"]
                elif header["name"].lower() == "from":
                    sender = header["value"]
            
            body_text = "No plain text body found."
            if 'parts' in payload:
                for part in payload['parts']:
                    if part['mimeType'] == 'text/plain':
                        data = part['body'].get('data', '')
                        if data:
                            body_text = base64.urlsafe_b64decode(data).decode('utf-8')
                        break
            elif 'body' in payload and 'data' in payload['body']:
                data = payload['body']['data']
                body_text = base64.urlsafe_b64decode(data).decode('utf-8')
                    
            email_entry = f"From: {sender}\nSubject: {subject}\nContent:\n{body_text}\n"
            compiled_emails.append(email_entry)
            
            print(f"📥 Pulled: {subject}")

        all_compiled_emails_string = "\n---\n".join(compiled_emails)

    # --- THE BATCH AI INTEGRATION WITH WEB SEARCH ---
    print("\n Sending data to Hermes and searching the live web...")
    
    # Use Vertex AI in Cloud Run (no API key needed - uses service account)
    # Fall back to API key for local development
    if os.getenv("K_SERVICE"):  # K_SERVICE is set automatically by Cloud Run
        ai_client = genai.Client(vertexai=True, project="real-sate-agent-work-flow", location="us-central1")
    else:
        ai_client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    
    # 2. Updated prompt to handle the scenario where there are no emails
    ai_prompt = f"""
    You are 'Hermes', a highly skilled real estate assistant. 
    
    Instructions:
    1. Read the compiled emails provided below. If it says [NO NEW EMAILS TODAY], skip the email summary completely.
    2. Perform a live web search to find 1-2 major, breaking real estate news headlines or interest rate updates from today (focusing on the Toronto/Canadian market and broad North American trends).
    3. Merge the email insights (if any) and your live web findings into a concise Daily Briefing.
    4. Keep the Sender and Subject attached to any email insights, and tag web findings as [Live Web Update].

    Compiled Emails:
    {all_compiled_emails_string}
    """
    
    response = ai_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=ai_prompt,
        config=types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())] 
        )
    )
    
    return response.text

if __name__ == "__main__":
    service = get_gmail_service()
    list_recent_messages(service)