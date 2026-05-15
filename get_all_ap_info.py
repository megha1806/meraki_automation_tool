import requests
import pandas as pd
import time
import urllib3

# -------------------- SSL WARNINGS --------------------
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

BASE_URL = "https://api.meraki.com/api/v1"

def get_headers(api_key):
    return {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}

def get_organizations(api_key):
    url = f"{BASE_URL}/organizations"
    resp = requests.get(url, headers=get_headers(api_key), verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_networks(api_key, org_id):
    url = f"{BASE_URL}/organizations/{org_id}/networks"
    resp = requests.get(url, headers=get_headers(api_key), verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_devices(api_key, network_id):
    url = f"{BASE_URL}/networks/{network_id}/devices"
    resp = requests.get(url, headers=get_headers(api_key), verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_ip_type(api_key, network_id, serial, model):
    if model.startswith("MR"):
        return "Not Applicable (AP)"
    url = f"{BASE_URL}/networks/{network_id}/devices/{serial}"
    resp = requests.get(url, headers=get_headers(api_key), verify=False)
    if resp.status_code == 200:
        ip_type = resp.json().get("ipType")
        if ip_type == "dhcp": return "via DHCP"
        elif ip_type == "static": return "statically assigned"
        else: return "Unknown"
    return "N/A"

def get_rf_profile(api_key, network_id, serial):
    url = f"{BASE_URL}/devices/{serial}/wireless/radio/settings"
    resp = requests.get(url, headers=get_headers(api_key), verify=False)
    rf_profile_name = "N/A"
    if resp.status_code == 200:
        rf_id = resp.json().get("rfProfileId")
        if rf_id:
            rf_profiles_url = f"{BASE_URL}/networks/{network_id}/wireless/rfProfiles"
            rf_profiles_resp = requests.get(rf_profiles_url, headers=get_headers(api_key), verify=False)
            if rf_profiles_resp.status_code == 200:
                for profile in rf_profiles_resp.json():
                    if profile["id"] == rf_id:
                        rf_profile_name = profile["name"]
                        break
    return rf_profile_name

def get_ethernet_lldp(api_key, serial):
    url = f"{BASE_URL}/devices/{serial}/switchPorts"
    resp = requests.get(url, headers=get_headers(api_key), verify=False)
    if resp.status_code == 200:
        for port in resp.json():
            if port.get("portId") == "1":
                return port.get("lldp", "N/A")
    return "N/A"

def prepare_all_ap_data(api_key, type="all", org_id=None, network_id=None):
    rows = []
    orgs = []

    if type == "all":
        orgs = get_organizations(api_key)
    elif type == "organization":
        if not org_id: raise ValueError("Org ID required")
        orgs = [{"id": org_id, "name": "N/A"}]
    elif type == "network":
        if not network_id: raise ValueError("Network ID required")
        for org in get_organizations(api_key):
            for net in get_networks(api_key, org["id"]):
                if net["id"] == network_id:
                    orgs = [{"id": org["id"], "name": org.get("name","N/A")}]
                    break
            if orgs: break
        if not orgs: raise ValueError("Network ID not found")

    for org in orgs:
        o_id = org["id"]
        networks = get_networks(api_key, o_id)
        for net in networks:
            n_id = net["id"]
            n_name = net.get("name", "N/A")
            if type == "network" and n_id != network_id: continue
            devices = get_devices(api_key, n_id)
            for dev in devices:
                serial = dev.get("serial")
                model = dev.get("model", "")
                if not model.startswith("MR"): continue  # Only APs
                name = dev.get("name", "N/A")
                lan_ip = dev.get("lanIp", "N/A")
                mac = dev.get("mac", "N/A")
                firmware = dev.get("firmware", "N/A")
                ip_type = get_ip_type(api_key, n_id, serial, model)
                rf_profile = get_rf_profile(api_key, n_id, serial)
                ethernet1 = get_ethernet_lldp(api_key, serial)

                rows.append({
                    "Organization": org.get("name", "N/A"),
                    "Network": n_name,
                    "Device Name": name,
                    "Serial": serial,
                    "Model": model,
                    "MAC": mac,
                    "LAN IP": lan_ip,
                    "IP Type": ip_type,
                    "Firmware": firmware,
                    "RF Profile": rf_profile,
                    "Ethernet 1 LLDP": ethernet1
                })
                time.sleep(0.1)

    return rows