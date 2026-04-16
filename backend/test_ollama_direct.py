"""Direct test of Ollama API."""
import requests
import json

url = "http://localhost:11434/api/generate"
payload = {
    "model": "phi3:mini",
    "prompt": "Say hello in one word",
    "stream": False
}

print("Sending request to Ollama...")
print(f"URL: {url}")
print(f"Payload: {json.dumps(payload, indent=2)}")
print()

try:
    response = requests.post(url, json=payload, timeout=30)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.text}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"\nGenerated text: {data.get('response', 'N/A')}")
    else:
        print(f"\nError: {response.text}")
        
except Exception as e:
    print(f"Exception: {type(e).__name__}: {str(e)}")
