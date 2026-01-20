import requests
import urllib3
import json

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def test_api():
    base_url = "https://webapi.grid-india.in/api/v1"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Origin': 'https://grid-india.in',
        'Referer': 'https://grid-india.in/',
        'Content-Type': 'application/json'
    }

    endpoints = [
        "/getOpenTender",
        "/tenders/open-tender",
        "/getTender",
        "/getAllFiles" 
    ]

    # Try GET
    print("\n--- Testing GET ---")
    for ep in endpoints:
        url = base_url + ep
        try:
            print(f"GET {url}...")
            resp = requests.get(url, verify=False, headers=headers, timeout=5)
            print(f"Status: {resp.status_code}")
            if resp.status_code == 200:
                print(resp.text[:200])
        except Exception as e:
            print(f"Error: {e}")

    # Try POST with some guesses
    print("\n--- Testing POST ---")
    payloads = [
        {"_source": "GRID-INDIA", "_type": "OPEN_TENDER"},
        {"source": "GRID-INDIA", "type": "OPEN_TENDER"},
        {}
    ]
    
    for ep in ["/getOpenTender", "/getTender", "/getAllFiles"]:
        url = base_url + ep
        for p in payloads:
            try:
                print(f"POST {url} with {p}...")
                resp = requests.post(url, json=p, verify=False, headers=headers, timeout=5)
                print(f"Status: {resp.status_code}")
                if resp.status_code == 200:
                    print(resp.text[:500])
                    # If success, break
                    if "retData" in resp.text:
                        print("SUCCESS!")
                        return
            except Exception as e:
                print(f"Error: {e}")

if __name__ == "__main__":
    test_api()
