import requests
import time
import urllib3

# -------------------- SSL WARNINGS --------------------
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# -------------------- FUNCTIONS --------------------

def get_organizations(api_key):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = "https://api.meraki.com/api/v1/organizations"
    resp = requests.get(url, headers=headers, verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_networks(api_key, org_id):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = f"https://api.meraki.com/api/v1/organizations/{org_id}/networks"
    resp = requests.get(url, headers=headers, verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_devices(api_key, network_id):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = f"https://api.meraki.com/api/v1/networks/{network_id}/devices"
    resp = requests.get(url, headers=headers, verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_device_status(api_key, org_id):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = f"https://api.meraki.com/api/v1/organizations/{org_id}/devices/statuses"
    resp = requests.get(url, headers=headers, verify=False)
    return resp.json() if resp.status_code == 200 else []

def get_device_firmware(api_key, serial):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = f"https://api.meraki.com/api/v1/devices/{serial}"
    resp = requests.get(url, headers=headers, verify=False)
    return resp.json().get("firmware", "N/A") if resp.status_code == 200 else "N/A"

def get_ip_type(api_key, serial):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = f"https://api.meraki.com/api/v1/devices/{serial}/managementInterface"
    resp = requests.get(url, headers=headers, verify=False)
    if resp.status_code == 200:
        data = resp.json()
        wan = data.get("wan1", {})
        if wan.get("usingStaticIp") is True:
            return "statically assigned"
        elif wan.get("usingStaticIp") is False:
            return "via DHCP"
    return "N/A"

def get_lldp_port1(api_key, serial):
    headers = {"X-Cisco-Meraki-API-Key": api_key, "Content-Type": "application/json"}
    url = f"https://api.meraki.com/api/v1/devices/{serial}/lldpCdp"
    resp = requests.get(url, headers=headers, verify=False)
    if resp.status_code == 200:
        ports = resp.json().get("ports", {})
        for port_id, port_data in ports.items():
            lldp = port_data.get("lldp", {})
            if lldp:
                system = lldp.get("systemName")
                port = lldp.get("portId")
                if system and port: return f"{system} / Port {port}"
                elif system: return system
            cdp = port_data.get("cdp", {})
            if cdp:
                system = cdp.get("deviceId")
                port = cdp.get("portId")
                if system and port: return f"{system} / Port {port}"
                elif system: return system
    return "N/A"

# -------------------- MAIN FUNCTION --------------------

def prepare_ap_data(api_key, type="all", org_id=None, network_id=None):
    """
    Returns a list of dicts for AP IP Type info
    type: "all", "organization", "network"
    """
    rows = []
    orgs = []

    if type == "all":
        orgs = get_organizations(api_key)
    elif type == "organization":
        if not org_id:
            raise ValueError("Organization ID is required for organization type")
        orgs = [{"id": org_id, "name": "N/A"}]
    elif type == "network":
        if not network_id:
            raise ValueError("Network ID is required for network type")
        networks = get_organizations(api_key)
        for org in networks:
            nets = get_networks(api_key, org["id"])
            for net in nets:
                if net["id"] == network_id:
                    orgs = [{"id": org["id"], "name": org.get("name", "N/A")}]
                    break
            if orgs:
                break
        if not orgs:
            raise ValueError("Network ID not found in any organization")

    for org in orgs:
        o_id = org["id"]
        o_name = org.get("name", "N/A")
        device_statuses = get_device_status(api_key, o_id)
        networks = get_networks(api_key, o_id)

        for net in networks:
            n_id = net["id"]
            n_name = net.get("name", "N/A")

            if type == "network" and n_id != network_id:
                continue

            devices = get_devices(api_key, n_id)
            for dev in devices:
                model = dev.get("model", "")
                if not model.startswith("MR"):
                    continue

                serial = dev.get("serial")
                name = dev.get("name", "N/A")
                lan_ip = dev.get("lanIp", "N/A")
                mac = dev.get("mac", "N/A")
                status = next((d.get("status") for d in device_statuses if d.get("serial") == serial), "N/A")
                firmware = get_device_firmware(api_key, serial)
                ip_type = get_ip_type(api_key, serial)
                lldp_port1 = get_lldp_port1(api_key, serial)

                rows.append({
                    "Organization": o_name,
                    "Network": n_name,
                    "Device Name": name,
                    "Serial": serial,
                    "Model": model,
                    "MAC": mac,
                    "Status": status,
                    "LAN IP": lan_ip,
                    "IP Type": ip_type,
                    "Firmware": firmware,
                    "Ethernet 1 LLDP": lldp_port1
                })

                time.sleep(0.1)

    return rows