from flask import Flask, render_template, request, jsonify, send_file
import get_ssid
from io import BytesIO

app = Flask(__name__)

# ------------------- Template Routes -------------------
@app.route("/")
def dashboard():
    return render_template("dashboard/dashboard.html")

@app.route("/meraki_platform")
def meraki_platform():
    return render_template("meraki/meraki_platform.html")

@app.route("/get_scripts")
def get_scripts():
    return render_template("get_scripts/get_scripts.html")

@app.route("/ssid_page")
def ssid_page():
    return render_template("get_scripts/get_ssid.html")

@app.route("/org")
def org():
    return render_template("org/org_input.html")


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
        # Prepare SSID data dynamically
        ssid_data = get_ssid.prepare_ssid_data(
            api_key=api_key,
            type=type_,
            org_id=org_id,
            network_id=network_id
        )
        return jsonify(ssid_data), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/download_ssid_excel", methods=["POST"])
def download_ssid_excel_route():
    data = request.json
    api_key = data.get("api_key")
    type_ = data.get("type")
    org_id = data.get("org_id") or None
    network_id = data.get("network_id") or None

    if not api_key:
        return jsonify({"error": "API Key is required"}), 400

    try:
        ssid_data = get_ssid.prepare_ssid_data(
            api_key=api_key,
            type=type_,
            org_id=org_id,
            network_id=network_id
        )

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
        return content
    except Exception as e:
        return str(e), 500
    
if __name__ == "__main__":
    app.run(debug=True)