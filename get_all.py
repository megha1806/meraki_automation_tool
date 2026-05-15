import requests
import urllib3
from io import StringIO
import csv

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://api.meraki.com/api/v1"

# ---------------------- HELPER FUNCTIONS ----------------------
def get_organization_info(api_key):
    url = f"{BASE_URL}/organizations"
    headers = {"X-Cisco-Meraki-API-Key": api_key}
    response = requests.get(url, headers=headers, verify=False)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to retrieve organizations: {response.status_code} - {response.text}")

def get_network_info(api_key, org_id):
    url = f"{BASE_URL}/organizations/{org_id}/networks"
    headers = {"X-Cisco-Meraki-API-Key": api_key}
    response = requests.get(url, headers=headers, verify=False)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to retrieve networks for org {org_id}: {response.status_code} - {response.text}")

def get_ssid_info(api_key, network_id):
    url = f"{BASE_URL}/networks/{network_id}/wireless/ssids"
    headers = {"X-Cisco-Meraki-API-Key": api_key}
    response = requests.get(url, headers=headers, verify=False)
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Skipping network {network_id}: {response.status_code} - {response.text}")
        return []

def format_entry(org, network, ssid):
    return {
        "Organization Name": org.get("name", ""),
        "Organization ID": org.get("id", ""),
        "Network Name": network.get("name", ""),
        "Network ID": network.get("id", ""),
        "SSID Name": ssid.get("name", ""),
        "SSID ID": ssid.get("number", ""),
        "Status": "Enabled" if ssid.get("enabled", False) else "Disabled",
        "Radius Servers": ", ".join([s["host"] for s in ssid.get("radiusServers", [])]),
        "Sign-on Method": ssid.get("splashPage", "N/A"),
        "Encryption Method": ssid.get("authMode", "N/A")
    }

# ---------------------- CORE FUNCTION ----------------------

def prepare_all_data(api_key, type="all", org_id=None, network_id=None):
    data_to_return = []

    if type == "all":
        orgs = get_organization_info(api_key)
        for org in orgs:
            networks = get_network_info(api_key, org["id"])
            for network in networks:
                ssids = get_ssid_info(api_key, network["id"])
                for ssid in ssids:
                    data_to_return.append(format_entry(org, network, ssid))

    elif type == "organization":
        if not org_id:
            raise Exception("Organization ID required for 'organization' type")
        orgs = get_organization_info(api_key)
        org_name = ""
        for org in orgs:
            if org["id"] == org_id:
                org_name = org["name"]
                networks = get_network_info(api_key, org_id)
                for network in networks:
                    ssids = get_ssid_info(api_key, network["id"])
                    for ssid in ssids:
                        data_to_return.append(format_entry({"id": org_id, "name": org_name}, network, ssid))
                break

    elif type == "network":
        if not network_id:
            raise Exception("Network ID required for 'network' type")
        orgs = get_organization_info(api_key)
        for org in orgs:
            networks = get_network_info(api_key, org["id"])
            for network in networks:
                if network["id"] == network_id:
                    ssids = get_ssid_info(api_key, network_id)
                    for ssid in ssids:
                        data_to_return.append(format_entry(org, network, ssid))
                    break
    else:
        raise Exception(f"Invalid type: {type}")

    return data_to_return

# ---------------------- CSV HELPER ----------------------

def convert_to_csv(data):
    if not data:
        return ""
    output = StringIO()
    fieldnames = list(data[0].keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in data:
        writer.writerow(row)
    return output.getvalue()