
import requests
import json

BASE_URL = "http://localhost:8000"

def test_sites():
    print("Testing /sites endpoint...")
    try:
        resp = requests.get(f"{BASE_URL}/sites")
        print(f"Status Code: {resp.status_code}")
        
        data = resp.json()
        print("Sites data:")
        print(json.dumps(data, indent=2))
        
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_sites()
