import requests
import urllib3
import csv
from io import StringIO, BytesIO

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# -------------------- FUNCTION --------------------
def fetch_meraki_mg_cellular_info(api_key):
    BASE_URL = 'https://api.meraki.com/api/v1'
    HEADERS = {
        'X-Cisco-Meraki-API-Key': api_key,
        'Content-Type': 'application/json'
    }

    final_data = []

    def get_organizations():
        url = f"{BASE_URL}/organizations"
        resp = requests.get(url, headers=HEADERS, verify=False)  # disable SSL verify
        return resp.json() if resp.status_code == 200 else []

    def get_networks(org_id):
        url = f"{BASE_URL}/organizations/{org_id}/networks"
        resp = requests.get(url, headers=HEADERS, verify=False)
        return resp.json() if resp.status_code == 200 else []

    def get_devices(org_id):
        url = f"{BASE_URL}/organizations/{org_id}/devices"
        resp = requests.get(url, headers=HEADERS, verify=False)
        return resp.json() if resp.status_code == 200 else []

    def get_device_imei_map(org_id):
        devices = get_devices(org_id)
        return {d['serial']: str(d.get('imei', 'N/A')) for d in devices}

    def get_device_sims(serial):
        url = f"{BASE_URL}/devices/{serial}/cellular/sims"
        resp = requests.get(url, headers=HEADERS, verify=False)
        return resp.json().get('sims', []) if resp.status_code == 200 else []

    def get_uplink_status(org_id):
        url = f"{BASE_URL}/organizations/{org_id}/cellularGateway/uplink/statuses"
        resp = requests.get(url, headers=HEADERS, verify=False)
        return resp.json() if resp.status_code == 200 else []

    def format_number(val):
        return str(val) if val else 'N/A'

    def format_iccid(val):
        return f'="{val}"' if val else 'N/A'

    organizations = get_organizations()
    for org in organizations:
        org_id = org['id']
        org_name = org['name']

        networks = get_networks(org_id)
        net_map = {n['id']: n['name'] for n in networks}

        devices = get_devices(org_id)
        device_map = {d['serial']: d for d in devices}

        imei_map = get_device_imei_map(org_id)
        uplink_data = get_uplink_status(org_id)

        if not uplink_data:
            continue

        for serial, device in device_map.items():
            model = device.get('model', '')
            if "MG" not in model:
                continue

            sims = get_device_sims(serial)
            if not sims:
                continue

            uplink_entry = next((u for u in uplink_data if u.get('serial') == serial), {})
            uplinks = uplink_entry.get('uplinks', [])

            for sim in sims:
                iccid = str(sim.get('iccid')) if sim.get('iccid') else 'N/A'
                matched_uplink = next((u for u in uplinks if str(u.get('iccid')) == iccid), {})

                final_data.append({
                    'Organization': org_name,
                    'Network': net_map.get(device.get('networkId'), 'N/A'),
                    'Device Name': device.get('name', 'N/A'),
                    'Model': model,
                    'Serial': serial,
                    'SIM': sim.get('slot', 'N/A'),
                    'Primary': sim.get('isPrimary', False),
                    'IMEI': imei_map.get(serial, 'N/A'),
                    'ICCID': format_iccid(iccid),
                    'IMSI': format_number(sim.get('imsi')),
                    'MSISDN': format_number(sim.get('msisdn')),
                    'Provider': matched_uplink.get('provider', 'N/A'),
                    'Status': matched_uplink.get('status', 'N/A')
                })

    return final_data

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