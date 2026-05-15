import requests
import csv
from io import StringIO

# -------------------- FUNCTION --------------------
def fetch_meraki_device_dns_info(api_key, type="all", org_id=None, network_id=None):
    BASE_URL = 'https://api.meraki.com/api/v1'
    HEADERS = {
        'X-Cisco-Meraki-API-Key': api_key,
        'Content-Type': 'application/json'
    }

    data_to_write = []

    def get_org_name(org_id):
        resp = requests.get(f"{BASE_URL}/organizations/{org_id}", headers=HEADERS, verify=False)
        return resp.json().get('name', 'Org') if resp.status_code == 200 else 'Org'

    def get_networks(org_id):
        resp = requests.get(f"{BASE_URL}/organizations/{org_id}/networks", headers=HEADERS, verify=False)
        return resp.json() if resp.status_code == 200 else []

    def get_devices(network_id):
        resp = requests.get(f"{BASE_URL}/networks/{network_id}/devices", headers=HEADERS, verify=False)
        return resp.json() if resp.status_code == 200 else []

    def get_management(serial):
        resp = requests.get(f"{BASE_URL}/devices/{serial}/managementInterface", headers=HEADERS, verify=False)
        return resp.json() if resp.status_code == 200 else {}

    # -------------------- MAIN LOGIC --------------------
    orgs = []
    if type == "all":
        orgs_resp = requests.get(f"{BASE_URL}/organizations", headers=HEADERS, verify=False)
        if orgs_resp.status_code != 200:
            raise Exception(f"Failed to get organizations: {orgs_resp.status_code}")
        orgs = orgs_resp.json()
    elif type == "organization" and org_id:
        orgs = [{"id": org_id, "name": get_org_name(org_id)}]

    for org in orgs:
        org_name = org.get("name", "")
        org_id_local = org.get("id", "")
        networks = []
        if type in ["all", "organization"]:
            networks = get_networks(org_id_local)
        elif type == "network" and network_id:
            networks = [{"id": network_id, "name": "Network"}]

        for network in networks:
            net_id = network.get("id", "")
            net_name = network.get("name", "")
            devices = get_devices(net_id)

            for device in devices:
                serial = device.get("serial", "")
                device_name = device.get("name", "")
                mgmt = get_management(serial)

                data_entry = {
                    "Organization": org_name,
                    "Organization ID": org_id_local,
                    "Network": net_name,
                    "Network ID": net_id,
                    "Serial": serial,
                    "Device Name": device_name,
                    "Active DDNS Hostname": mgmt.get("ddnsHostnames", {}).get("activeDdnsHostname", ""),
                    "DDNS Hostname WAN1": mgmt.get("ddnsHostnames", {}).get("ddnsHostnameWan1", ""),
                    "DDNS Hostname WAN2": mgmt.get("ddnsHostnames", {}).get("ddnsHostnameWan2", ""),
                    "WAN1 Enabled": mgmt.get("wan1", {}).get("wanEnabled", ""),
                    "WAN1 Using Static IP": mgmt.get("wan1", {}).get("usingStaticIp", ""),
                    "WAN1 Static IP": mgmt.get("wan1", {}).get("staticIp", ""),
                    "WAN1 Static Subnet Mask": mgmt.get("wan1", {}).get("staticSubnetMask", ""),
                    "WAN1 Static Gateway IP": mgmt.get("wan1", {}).get("staticGatewayIp", ""),
                    "WAN1 Static DNS": ', '.join(mgmt.get("wan1", {}).get("staticDns", [])),
                    "WAN1 VLAN": mgmt.get("wan1", {}).get("vlan", ""),
                    "WAN2 Enabled": mgmt.get("wan2", {}).get("wanEnabled", ""),
                    "WAN2 Using Static IP": mgmt.get("wan2", {}).get("usingStaticIp", ""),
                    "WAN2 Static IP": mgmt.get("wan2", {}).get("staticIp", ""),
                    "WAN2 Static Subnet Mask": mgmt.get("wan2", {}).get("staticSubnetMask", ""),
                    "WAN2 Static Gateway IP": mgmt.get("wan2", {}).get("staticGatewayIp", ""),
                    "WAN2 Static DNS": ', '.join(mgmt.get("wan2", {}).get("staticDns", [])),
                    "WAN2 VLAN": mgmt.get("wan2", {}).get("vlan", "")
                }

                data_to_write.append(data_entry)

    return data_to_write

# -------------------- CONVERT TO CSV --------------------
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