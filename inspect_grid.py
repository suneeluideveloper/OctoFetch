
import requests
import re
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def inspect_js():
    # URL found in HTML: /assets/index-CgfVymVa.js
    url = "https://grid-india.in/assets/index-CgfVymVa.js"
    print(f"Fetching {url}...")
    try:
        response = requests.get(url, verify=False, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Referer': 'https://grid-india.in/'
        })
        if response.status_code == 200:
            content = response.text
            print(f"Fetched {len(content)} bytes.")
            
            # Simple regex to find URLs or API endpoints
            # Looking for http... or /api...
            urls = re.findall(r'https?://[^\s"\']+', content)
            paths = re.findall(r'/[a-zA-Z0-9_/-]+\?*[a-zA-Z0-9_=&]*', content)
            
            print("\nPossible URLs:")
            for u in set(urls):
                if 'grid-india' in u or 'api' in u:
                    print(u)
                    
            print("\nPossible API Paths:")
            # Filter naive paths
            for p in set(paths):
                if 'api' in p or 'tender' in p or 'json' in p:
                    print(p)
                    
            # Look for specific keywords like "axios.get(" etc
            print("\nContexts:")
            api_calls = re.findall(r'["\']/[^"\']*api[^"\']*["\']', content)
            print(api_calls)

        else:
            print(f"Failed to fetch JS: {response.status_code}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    inspect_js()
