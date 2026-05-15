from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session
import get_ssid
import get_all
from io import BytesIO, StringIO
import get_all_client_count
import get_ap_ip_type  
from get_all_device_dns import fetch_meraki_device_dns_info
from get_all_mg_cellular_info import fetch_meraki_mg_cellular_info, convert_to_csv as mg_convert_to_csv
from get_all_org_info import prepare_ssid_data, convert_to_csv as org_convert_to_csv
import csv
import get_all_org_snmp_info as snmp_module
import psycopg2

app = Flask(__name__)
app.secret_key = "meraki_secret_key"

# ------------------- Template Routes -------------------
@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        conn = psycopg2.connect(
            host="localhost",
            database="Automationtool",
            user="postgres",
            password="khyaThi@18"
        )

        cursor = conn.cursor()

        cursor.execute("""
            SELECT users.name, users.username, roles.role_name
            FROM users
            JOIN roles ON users.role_id = roles.id
            WHERE users.username=%s
        """, (username,))

        user = cursor.fetchone()

        conn.close()

        if user:
            session["logged_in"] = True
            session["name"] = user[0]
            session["username"] = user[1]
            session["role"] = user[2].strip().upper()

            return redirect(url_for("dashboard"))

        return render_template("login.html", error="Invalid Username or Password")

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    print("ROLE FROM DB:", session.get("role"))
    return render_template(
        "dashboard/dashboard.html",
        role=session.get("role")
    )

def require_roles(allowed_roles):
    if not session.get("logged_in"):
        return False

    role = session.get("role")

    # Admin always allowed
    if role == "ADMIN":
        return True

    return role in allowed_roles

@app.route("/meraki_platform")
def meraki_platform():
    return render_template("meraki/meraki_platform.html")

@app.route("/get_scripts")
def get_scripts():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if not require_roles(["ADMIN", "HCL_USER"]):
        return "Access Denied", 403

    return render_template("get_scripts/get_scripts.html")

@app.route("/ssid_page")
def ssid_page():
    return render_template("get_scripts/get_ssid.html")

@app.route("/org")
def org():
    return render_template("org/org_input.html")

@app.route("/get_all_page")
def get_all_page():
    return render_template("get_scripts/get_all.html")

# ------------------- API Routes -------------------
@app.route("/get_ssid_data", methods=["POST"])
def get_ssid_data_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type", "all")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        ssid_data = get_ssid.prepare_ssid_data(api_key, type_, org_id, network_id)
        return jsonify(ssid_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/download_ssid_excel", methods=["POST"])
def download_ssid_excel_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        ssid_data = get_ssid.prepare_ssid_data(api_key, type_, org_id, network_id)
        if not ssid_data:
            return jsonify({"error": "No data available to download"}), 400

        csv_data = get_ssid.convert_to_csv(ssid_data)
        buffer = BytesIO()
        buffer.write(csv_data.encode("utf-8"))
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="text/csv",
            as_attachment=True,
            download_name="meraki_ssid_info.csv"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    
@app.route("/preview_get_ssid")
def preview_get_ssid():
    try:
        with open("get_ssid.py", "r") as f:
            content = f.read()

        return content, 200, {'Content-Type': 'text/plain; charset=utf-8'}

    except Exception as e:
        return str(e), 500    

# ---------------- GET ALL ----------------
@app.route("/get_all_data", methods=["POST"])
def get_all_data_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type", "all")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        all_data = get_all.prepare_all_data(api_key, type_, org_id, network_id)
        return jsonify(all_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/download_get_all", methods=["POST"])
def download_get_all_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        all_data = get_all.prepare_all_data(api_key, type_, org_id, network_id)
        if not all_data:
            return jsonify({"error": "No data available to download"}), 400

        csv_data = get_all.convert_to_csv(all_data)
        buffer = BytesIO()
        buffer.write(csv_data.encode("utf-8"))
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="text/csv",
            as_attachment=True,
            download_name="meraki_all_info.csv"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    
@app.route("/preview_get_all")
def preview_get_all():
    try:
        # Adjust the path to where your get_all.py file is
        with open("get_all.py", "r") as f:
            content = f.read()
        return content
    except Exception as e:
        return str(e), 500

# ---------- GET_ALL-SSID-CLIENT_COUNT PAGE ----------
@app.route("/get_all_client_count_page")
def get_all_client_count_page():
    return render_template("get_scripts/get_all_client_count.html")

@app.route("/run_get_all_client_count", methods=["POST"])
def run_get_all_client_count():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        result = get_all_client_count.fetch_meraki_client_count(api_key)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/download_get_all_client_count", methods=["POST"])
def download_get_all_client_count():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        result = get_all_client_count.fetch_meraki_client_count(api_key)
        csv_data = get_all_client_count.convert_to_csv(result)
        buffer = BytesIO()
        buffer.write(csv_data.encode("utf-8"))
        buffer.seek(0)
        return send_file(
            buffer,
            mimetype="text/csv",
            as_attachment=True,
            download_name="meraki_client_count.csv"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/preview_get_all_client_count")
def preview_get_all_client_count():
    try:
        with open("get_all_client_count.py", "r") as f:
            content = f.read()
        return content
    except Exception as e:
        return str(e), 500

# ---------- GET_ALL-AP-IP-TYPE PAGE ----------
@app.route("/get_ap_ip_type_page")
def get_ap_ip_type_page():
    return render_template("get_scripts/get_ap_ip_type.html")

@app.route("/get_ap_ip_type_data", methods=["POST"])
def get_ap_ip_type_data_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type", "all")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        ap_data = get_ap_ip_type.prepare_ap_data(  # You’ll create this function in your .py
            api_key=api_key,
            type=type_,
            org_id=org_id,
            network_id=network_id
        )
        return jsonify(ap_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/download_ap_ip_type", methods=["POST"])
def download_ap_ip_type():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type")
    org_id = data.get("org_id") or None
    network_id = data.get("network_id") or None

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        ap_data = get_ap_ip_type.prepare_ap_data(api_key=api_key, type=type_, org_id=org_id, network_id=network_id)
        if not ap_data:
            return jsonify({"error": "No data available"}), 400

        # Convert to CSV
        import csv
        from io import StringIO

        output = StringIO()
        fieldnames = list(ap_data[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in ap_data:
            writer.writerow(row)

        buffer = BytesIO()
        buffer.write(output.getvalue().encode("utf-8"))
        buffer.seek(0)

        return send_file(buffer, mimetype="text/csv", as_attachment=True, download_name="Meraki_AP_IP_Type.csv")
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/preview_ap_ip_type")
def preview_ap_ip_type():
    try:
        with open("get_ap_ip_type.py", "r") as f:
            content = f.read()
        return content
    except Exception as e:
        return str(e), 500

# ---------- GET_ALL-AP-INFO PAGE ----------
@app.route("/get_all_ap_info_page")
def get_all_ap_info_page():
    return render_template("get_scripts/get_all_ap_info.html")

@app.route("/get_all_ap_info_data", methods=["POST"])
def get_all_ap_info_data():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type", "all")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        from get_all_ap_info import prepare_all_ap_data  # your .py function
        ap_data = prepare_all_ap_data(
            api_key=api_key,
            type=type_,
            org_id=org_id,
            network_id=network_id
        )
        return jsonify(ap_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/download_all_ap_info", methods=["POST"])
def download_all_ap_info():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type")
    org_id = data.get("org_id") or None
    network_id = data.get("network_id") or None

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        from get_all_ap_info import prepare_all_ap_data
        ap_data = prepare_all_ap_data(api_key=api_key, type=type_, org_id=org_id, network_id=network_id)
        if not ap_data:
            return jsonify({"error": "No data available"}), 400

        # Convert to CSV
        import csv
        from io import StringIO, BytesIO
        from flask import send_file

        output = StringIO()
        fieldnames = list(ap_data[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in ap_data:
            writer.writerow(row)

        buffer = BytesIO()
        buffer.write(output.getvalue().encode("utf-8"))
        buffer.seek(0)

        return send_file(buffer,
                         mimetype="text/csv",
                         as_attachment=True,
                         download_name="Meraki_All_AP_Info.csv")
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/preview_all_ap_info")
def preview_all_ap_info():
    try:
        with open("get_all_ap_info.py", "r") as f:
            content = f.read()
        return content
    except Exception as e:
        return str(e), 500

# ---------- GET_ALL-DEVICES-DNS PAGE ----------
@app.route("/get_all_device_dns_page")
def get_all_device_dns_page():
    return render_template("get_scripts/get_all_device_dns.html")


@app.route("/get_device_dns_data", methods=["POST"])
def get_device_dns_data_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type", "all")
    org_id = data.get("org_id")
    network_id = data.get("network_id")

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        # Use the function from your get_all_device_dns.py
        from get_all_device_dns import fetch_meraki_device_dns_info
        device_data = fetch_meraki_device_dns_info(api_key=api_key, type=type_, org_id=org_id, network_id=network_id)
        return jsonify(device_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/download_device_dns_excel", methods=["POST"])
def download_device_dns_excel():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type")
    org_id = data.get("org_id") or None
    network_id = data.get("network_id") or None

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        from get_all_device_dns import fetch_meraki_device_dns_info
        device_data = fetch_meraki_device_dns_info(api_key=api_key, type=type_, org_id=org_id, network_id=network_id)
        if not device_data:
            return jsonify({"error": "No data available"}), 400

        import csv
        from io import BytesIO, StringIO
        output = StringIO()
        fieldnames = list(device_data[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        for row in device_data:
            writer.writerow(row)

        buffer = BytesIO()
        buffer.write(output.getvalue().encode("utf-8"))
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="text/csv",
            as_attachment=True,
            download_name="Meraki_Device_DNS_Info.csv"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/preview_device_dns_file")
def preview_device_dns_file():
    try:
        with open("get_all_device_dns.py", "r") as f:
            content = f.read()
        return content
    except Exception as e:
        return str(e), 500

# ---------- GET_ALL-DEVICES-DNS PAGE ----------
@app.route("/get_all_mg_cellular_info_page")
def get_all_mg_cellular_info_page():
    return render_template("get_scripts/get_all_mg_cellular_info.html")

@app.route("/run_get_all_mg_cellular_info", methods=["POST"])
def run_get_all_mg_cellular_info():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        result = fetch_meraki_mg_cellular_info(api_key)
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/download_get_all_mg_cellular_info", methods=["POST"])
def download_get_all_mg_cellular_info():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        result = fetch_meraki_mg_cellular_info(api_key)
        csv_data = mg_convert_to_csv(result)
        buffer = BytesIO()
        buffer.write(csv_data.encode("utf-8"))
        buffer.seek(0)
        return send_file(buffer, mimetype="text/csv", as_attachment=True, download_name="meraki_mg_cellular_info.csv")
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route("/preview_get_all_mg_cellular_info")
def preview_get_all_mg_cellular_info():
    try:
        with open("get_all_mg_cellular_info.py", "r") as f:
            content = f.read()
        return content
    except Exception as e:
        return str(e), 500   


# ---------- GET_ALL-DEVICES-DNS PAGE ----------
@app.route("/get_all_org_info_page")
def get_all_org_info_page():
    return render_template("get_scripts/get_all_org_info.html")

@app.route("/run_get_all_org_info", methods=["POST"])
def run_get_all_org_info():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        # Fetch all orgs/networks/SSIDs
        all_data = prepare_ssid_data(api_key, type="all")
        return jsonify(all_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/download_get_all_org_info", methods=["POST"])
def download_get_all_org_info():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        all_data = prepare_ssid_data(api_key, type="all")
        csv_content = org_convert_to_csv(all_data)
        output = BytesIO()
        output.write(csv_content.encode())
        output.seek(0)
        return send_file(
            output,
            mimetype="text/csv",
            as_attachment=True,
            download_name="meraki_all_ssids.csv"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/preview_get_all_org_info")
def preview_get_all_org_info():
    try:
        with open("get_all_org_info.py", "r") as f:
            content = f.read()
        return content, 200, {'Content-Type': 'text/plain; charset=utf-8'}
    except Exception as e:
        return str(e), 500
    
# ---------- GET_ALL-ORG-SNMP PAGE ----------
@app.route("/get_all_org_snmp_page")
def get_all_org_snmp_page():
    return render_template("get_scripts/get_all_org_snmp_info.html")

@app.route("/run_all_org_snmp", methods=["POST"])
def run_all_org_snmp():
    data = request.get_json()
    api_key = data.get("api_key")
    if not api_key:
        return jsonify({"error": "API Key missing"}), 400
    try:
        orgs = snmp_module.get_organizations(api_key)
        all_snmp_data = []
        for org in orgs:
            snmp = snmp_module.get_snmp_settings(org["id"], api_key)
            all_snmp_data.append({
                "Organization Name": org.get("name", ""),
                "Organization ID": org.get("id", ""),
                "V2 Enabled": snmp.get("v2cEnabled", ""),
                "V3 Enabled": snmp.get("v3Enabled", ""),
                "V3 Auth Mode": snmp.get("v3AuthMode", ""),
                "V3 Privacy Mode": snmp.get("v3PrivMode", ""),
                "Peer IPs": ", ".join([peer.get("ip","") for peer in snmp.get("peerIps", []) if "ip" in peer])
            })
        return jsonify(all_snmp_data), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    
@app.route("/download_all_org_snmp", methods=["POST"])
def download_all_org_snmp():
    data = request.get_json()
    api_key = data.get("api_key")

    if not api_key:
        return jsonify({"error": "API Key missing"}), 400

    try:
        orgs = snmp_module.get_organizations(api_key)

        output = StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Organization Name",
            "Organization ID",
            "V2 Enabled",
            "V3 Enabled",
            "V3 Auth Mode",
            "V3 Privacy Mode",
            "Peer IPs"
        ])

        for org in orgs:
            snmp = snmp_module.get_snmp_settings(org["id"], api_key)

            writer.writerow([
                org.get("name",""),
                org.get("id",""),
                snmp.get("v2cEnabled",""),
                snmp.get("v3Enabled",""),
                snmp.get("v3AuthMode",""),
                snmp.get("v3PrivMode",""),
                ", ".join([peer.get("ip","") for peer in snmp.get("peerIps",[]) if "ip" in peer])
            ])

        # 🔥 IMPORTANT FIX HERE
        buffer = BytesIO()
        buffer.write(output.getvalue().encode("utf-8"))
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="text/csv",
            as_attachment=True,
            download_name="meraki_all_org_snmp.csv"
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/put_scripts_page")
def put_scripts_page():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if not require_roles(["ADMIN"]):
        return "Access Denied", 403

    return render_template("put_scripts/put_scripts.html")

@app.route("/set_scripts_page")
def set_scripts_page():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    if not require_roles(["ADMIN"]):
        return "Access Denied", 403

    return render_template("set_scripts/set_scripts.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# if __name__ == "__main__":
#     app.run(debug=True)

import webbrowser

if __name__ == "__main__":
    webbrowser.open("http://127.0.0.1:5000/")
    app.run(debug=True)    