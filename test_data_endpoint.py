
import requests
import json

BASE_URL = "http://localhost:8000"

def test_data():
    print("Testing /data endpoint...")
    try:
        resp = requests.get(f"{BASE_URL}/data")
        print(f"Status Code: {resp.status_code}")
        
        data = resp.json()
        if "error" in data:
            print(f"ERROR returned from API: {data['error']}")
        else:
            items = data.get("data", [])
            print(f"Received {len(items)} items.")
            if len(items) > 0:
                print("First item sample:")
                print(json.dumps(items[0], indent=2))
                
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_data()
