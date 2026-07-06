import os
from dotenv import load_dotenv
import serpapi  

load_dotenv()

def search_real_estate(query):
    params = {
        "engine": "google",
        "q": query,
        "api_key": os.getenv("SERPAPI_KEY")
    }
    client = serpapi.Client(api_key=os.getenv("SERPAPI_KEY"))
    results = client.search(params)
    
    # Extract organic results if present
    if "organic_results" in results:
        return results["organic_results"]
    return []

if __name__ == "__main__":
    test_query = "real estate market updates 2026"
    news_results = search_real_estate(test_query)
    
    print("--- SEARCH RESULTS ---")
    for item in news_results[:3]: # Printing the top 3 results
        print(f"Title: {item.get('title')}")
        print(f"Snippet: {item.get('snippet')}")
        print("-" * 20)