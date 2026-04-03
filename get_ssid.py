import requests

BASE_URL = "https://api.meraki.com/api/v1"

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
        # Instead of raising, just return empty list to continue
        print(f"Skipping network {network_id}: {response.status_code} - {response.text}")
        return []

def get_org_name(api_key, org_id):
    """Fetch organization name from org ID"""
    orgs = get_organization_info(api_key)
    for org in orgs:
        if org["id"] == org_id:
            return org.get("name", "")
    return ""

def get_network_name(api_key, network_id):
    """Fetch network name from network ID by checking all orgs"""
    orgs = get_organization_info(api_key)
    for org in orgs:
        networks = get_network_info(api_key, org["id"])
        for network in networks:
            if network["id"] == network_id:
                return network.get("name", ""), org.get("id", ""), org.get("name", "")
    return "", "", ""

def prepare_ssid_data(api_key, type="all", org_id=None, network_id=None):
    data_to_return = []

    if type == "all":
        orgs = get_organization_info(api_key)
        for org in orgs:
            networks = get_network_info(api_key, org["id"])
            for network in networks:
                ssids = get_ssid_info(api_key, network["id"])
                for ssid in ssids:
                    data_to_return.append(format_ssid_entry(org, network, ssid))

    elif type == "organization":
        if not org_id:
            raise Exception("Organization ID is required for type 'organization'")
        org_name = get_org_name(api_key, org_id)
        networks = get_network_info(api_key, org_id)
        for network in networks:
            ssids = get_ssid_info(api_key, network["id"])
            for ssid in ssids:
                data_to_return.append(format_ssid_entry({"id": org_id, "name": org_name}, network, ssid))

    elif type == "network":
        if not network_id:
            raise Exception("Network ID is required for type 'network'")
        network_name, org_id_found, org_name_found = get_network_name(api_key, network_id)
        ssids = get_ssid_info(api_key, network_id)
        for ssid in ssids:
            data_to_return.append(format_ssid_entry(
                {"id": org_id_found, "name": org_name_found},
                {"id": network_id, "name": network_name},
                ssid
            ))

    else:
        raise Exception(f"Invalid type: {type}")

    return data_to_return

def format_ssid_entry(org, network, ssid):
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

# Optional helper to convert JSON to CSV string for Flask download
def convert_to_csv(data):
    import csv
    from io import StringIO

    if not data:
        return ""

    output = StringIO()
    fieldnames = list(data[0].keys())
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for row in data:
        writer.writerow(row)
    return output.getvalue()