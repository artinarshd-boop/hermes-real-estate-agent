import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def save_message(phone_number: str, role: str, content: str):
    """Inserts a new message into the database."""
    data = {
        "phone_number": phone_number,
        "role": role,
        "content": content
    }
    supabase.table("messages").insert(data).execute()

def get_recent_messages(phone_number: str, limit: int = 5):
    """Retrieves the most recent messages for a specific client (The Sliding Window)."""
    response = supabase.table("messages") \
        .select("role, content") \
        .eq("phone_number", phone_number) \
        .order("created_at", desc=True) \
        .limit(limit) \
        .execute()
    
    # Supabase returns data descending (newest first). 
    # We must reverse it so the AI reads the history in chronological order.
    messages = response.data[::-1]
    return messages

def get_unique_client_phones():
    """Retrieves all unique client phone numbers from the database messages table."""
    try:
        response = supabase.table("messages").select("phone_number").execute()
        # Retrieve distinct values and sort them
        phones = sorted(list(set(msg["phone_number"] for msg in response.data)))
        return phones if phones else ["+15551234567"]
    except Exception as e:
        print(f"Error querying client phone numbers: {e}")
        # Fallback to default testing phone number
        return ["+15551234567"]

if __name__ == "__main__":
    # Test the database connection
    test_phone = "+15551234567"
    
    # 1. Save a mock conversation
    save_message(test_phone, "user", "Does the Main St property have a new HVAC?")
    save_message(test_phone, "assistant", "Yes, the HVAC was replaced in 2024.")
    save_message(test_phone, "user", "Great. Are pets allowed?")
    
    # 2. Retrieve the sliding window
    history = get_recent_messages(test_phone)
    
    print("--- RETRIEVED SLIDING WINDOW ---")
    for msg in history:
        print(f"[{msg['role'].upper()}]: {msg['content']}")
