import requests
import csv
import datetime
from io import StringIO

# -------------------- FUNCTION --------------------
def fetch_meraki_client_count(api_key):
    BASE_URL = 'https://api.meraki.com/api/v1'
    end_time = datetime.datetime.now()
    start_time = end_time - datetime.timedelta(days=7)
    TIMESPAN = int((end_time - start_time).total_seconds())

    HEADERS = {
        'X-Cisco-Meraki-API-Key': api_key,
        'Content-Type': 'application/json'
    }

    data_to_write = []

    # ----------- GET ORGANIZATIONS -----------
    org_resp = requests.get(f"{BASE_URL}/organizations", headers=HEADERS, verify=False)
    if org_resp.status_code != 200:
        raise Exception(f"Failed to get organizations: {org_resp.status_code} - {org_resp.text}")
    orgs = org_resp.json()

    for org in orgs:
        org_id = org['id']
        org_name = org['name']

        # ----------- GET NETWORKS -----------
        net_resp = requests.get(f"{BASE_URL}/organizations/{org_id}/networks", headers=HEADERS, verify=False)
        if net_resp.status_code != 200:
            continue
        networks = net_resp.json()

        for network in networks:
            network_id = network['id']
            network_name = network['name']

            # ----------- GET SSIDs -----------
            ssid_resp = requests.get(f"{BASE_URL}/networks/{network_id}/wireless/ssids", headers=HEADERS, verify=False)
            if ssid_resp.status_code != 200:
                continue
            ssids = ssid_resp.json()

            for ssid in ssids:
                ssid_id = ssid['number']
                ssid_name = ssid['name']
                status = "Enabled" if ssid['enabled'] else "Disabled"
                radius_servers = ', '.join([s['host'] for s in ssid.get('radiusServers', [])])
                sign_on_method = ssid.get('splashPage', 'N/A')
                encryption_method = ssid.get('authMode', 'N/A')

                # ----------- CLIENT COUNT -----------
                client_count = 0
                if ssid['enabled']:
                    unique_macs = set()
                    params = {"timespan": TIMESPAN, "perPage": 1000}
                    url = f"{BASE_URL}/networks/{network_id}/clients"

                    while True:
                        resp = requests.get(url, headers=HEADERS, params=params, verify=False)
                        if resp.status_code != 200:
                            break
                        clients = resp.json()
                        if not clients:
                            break
                        for client in clients:
                            if client.get('ssid') == ssid_name:
                                unique_macs.add(client.get('mac'))
                        # Pagination
                        if 'link' in resp.headers and 'rel="next"' in resp.headers['link']:
                            last_id = clients[-1]['id']
                            params['startingAfter'] = last_id
                        else:
                            break
                    client_count = len(unique_macs)

                # ----------- DATA ENTRY -----------
                data_entry = {
                    'Organization Name': org_name,
                    'Organization ID': org_id,
                    'Network Name': network_name,
                    'Network ID': network_id,
                    'SSID Name': ssid_name,
                    'SSID ID': ssid_id,
                    'Status': status,
                    'Radius Servers': radius_servers,
                    'Sign-on Method': sign_on_method,
                    'Encryption Method': encryption_method,
                    'Client Count (Last 7 Days)': client_count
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