from flask import Flask, render_template

app = Flask(__name__)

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
    return render_template("ssid/ssid_page.html")

@app.route("/org")
def org():
    return render_template("org/org_input.html")

if __name__ == "__main__":
    app.run(debug=True)