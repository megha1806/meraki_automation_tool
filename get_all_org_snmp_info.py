# get_all_org_snmp.py
import json
import urllib.request
import urllib.error
import time

BASE_URL = "https://api.meraki.com/api/v1"

def make_api_call(url, api_key):
    """Safe API call with urllib and 429 retry"""
    headers = {
        "X-Cisco-Meraki-API-Key": api_key,
        "Content-Type": "application/json"
    }
    req = urllib.request.Request(url, headers=headers)
    while True:
        try:
            with urllib.request.urlopen(req) as response:
                if response.status == 200:
                    return json.loads(response.read().decode())
                elif response.status == 429:
                    retry_after = int(response.headers.get("Retry-After", 1))
                    print(f"Rate limited. Retrying after {retry_after}s")
                    time.sleep(retry_after)
                else:
                    print(f"API call failed: {response.status}")
                    return None
        except urllib.error.HTTPError as e:
            if e.code == 429:
                retry_after = int(e.headers.get("Retry-After", 1))
                print(f"Rate limited. Retrying after {retry_after}s")
                time.sleep(retry_after)
            else:
                print(f"HTTPError: {e.code} - {e.reason}")
                return None
        except Exception as e:
            print(f"Error: {e}")
            return None

def get_organizations(api_key):
    url = f"{BASE_URL}/organizations"
    data = make_api_call(url, api_key)
    if isinstance(data, list):
        return data
    return []

def get_snmp_settings(org_id, api_key):
    url = f"{BASE_URL}/organizations/{org_id}/snmp"
    data = make_api_call(url, api_key)
    if isinstance(data, dict):
        return data
    return {}

# Example usage when run standalone
if __name__ == "__main__":
    API_KEY = input("Enter your Meraki API Key: ").strip()
    orgs = get_organizations(API_KEY)
    for org in orgs:
        org_id = org["id"]
        org_name = org["name"]
        snmp = get_snmp_settings(org_id, API_KEY)
        print(f"{org_name} ({org_id}): {snmp}")