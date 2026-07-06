import os
from dotenv import load_dotenv
from google import genai

# Load your existing GOOGLE_API_KEY from the .env file
load_dotenv()

def draft_reply(user_message):
    # Use Vertex AI in Cloud Run (no API key needed - uses service account)
    # Fall back to API key for local development
    if os.getenv("K_SERVICE"):  # K_SERVICE is set automatically by Cloud Run
        client = genai.Client(vertexai=True, project="real-sate-agent-work-flow", location="us-central1")
    else:
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    
    # The drafting instructions for Hermes
    prompt = f"""
    You are 'Hermes', a highly skilled real estate assistant. 
    Draft a polite, professional, and concise text message reply to the following client message.
    Keep it friendly, action-oriented, and ready to be sent via WhatsApp.
    
    Client Message:
    {user_message}
    """
    
    # Generate the draft using the fast flash model
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    
    return response.text