import os
import shutil
import pandas as pd

# ==========================================
# 1. Paths & Configurations
# ==========================================
SOURCE_FOLDER = r"\\dsvwditmeus1049.dover-global.net\sumft\MFT_Root\dbs\backup\ncm_show_dailybackups\Report"
PROJECT_FOLDER = r"C:\Users\10091062\OneDrive - Dover Corporation\Desktop\Automation_Tool\Switch_Inventory"

# The two designated folders
DOWNLOAD_FOLDER = os.path.join(PROJECT_FOLDER, "download_from_solarwinds")
REPORT_FOLDER = os.path.join(PROJECT_FOLDER, "switch_inventory_report")

# Final output file path
OUTPUT_FILE = os.path.join(REPORT_FOLDER, "Switch_Inventory.xlsx")

# Create both folders if they don't exist yet
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)
os.makedirs(REPORT_FOLDER, exist_ok=True)

# ==========================================
# 2. Find and Download Latest Network Report
# ==========================================
print("Searching for the latest report on the network...")
network_reports = []

try:
    for file in os.listdir(SOURCE_FOLDER):
        if file.endswith(".xlsx") and "All Network Device Report" in file:
            network_reports.append(os.path.join(SOURCE_FOLDER, file))
except FileNotFoundError:
    print(f"Error: Could not access the network path: {SOURCE_FOLDER}")
    exit()

if not network_reports:
    print("No Network Device Report found in the source folder.")
    exit()

# Find latest report based on modification time
latest_report = max(network_reports, key=os.path.getmtime)
downloaded_file_path = os.path.join(DOWNLOAD_FOLDER, os.path.basename(latest_report))

# Copy report to the download_from_solarwinds folder
shutil.copy2(latest_report, downloaded_file_path)

print("=" * 60)
print("Download Successful")
print(f"Latest Report : {os.path.basename(latest_report)}")
print(f"Saved To      : {downloaded_file_path}")
print("=" * 60)

# ==========================================
# 3. Process the Downloaded Report
# ==========================================
print(f"\nReading Excel file: {os.path.basename(downloaded_file_path)}...")

# Header is row 3 (index 2)
df = pd.read_excel(downloaded_file_path, header=2)

# Clean column names
df.columns = df.columns.astype(str).str.strip()

# Remove completely empty rows
df = df.dropna(how="all")

# Clean important columns
columns_to_clean = [
    "Node Name", "NodeType", "IP Address", 
    "Machine Type", "Service Tag", "IOS Version", "Status"
]

for col in columns_to_clean:
    if col in df.columns:
        df[col] = df[col].fillna("").astype(str).str.strip()

# Remove rows without hostname
df = df[df["Node Name"] != ""]

# Filter Switches only (Case-insensitive)
switches = df[df["NodeType"].str.contains("Switch", case=False, na=False)]

# Remove Meraki Dashboard / virtual devices
switches = switches[~switches["NodeType"].str.contains("Meraki", case=False, na=False)]

# Remove rows without IP
switches = switches[switches["IP Address"] != ""]

print(f"Total Switches Found: {len(switches)}")

# ==========================================
# 4. Create Final Inventory Report
# ==========================================
# Reset the index so Pandas maps the extracted series correctly
switches = switches.reset_index(drop=True)

inventory = pd.DataFrame()

# Populate Inventory DataFrame
inventory["#"] = range(1, len(switches) + 1)
inventory["Hostname"] = switches["Node Name"]
inventory["Switch Type"] = switches["NodeType"]
inventory["IP Address"] = switches["IP Address"]
inventory["Model"] = switches["Machine Type"]
inventory["Serial Number"] = switches["Service Tag"]

# Clean up SW Version
if "IOS Version" in switches.columns:
    inventory["SW Version"] = (
        switches["IOS Version"]
        .replace("nan", "")
        .str.split(",")
        .str[0]
        .str.strip()
    )
else:
    inventory["SW Version"] = ""

inventory["Status"] = switches["Status"]

# Final cleanup (ensure no blank hostnames snuck through)
inventory = inventory[inventory["Hostname"].str.strip() != ""]
inventory.reset_index(drop=True, inplace=True)
inventory["#"] = range(1, len(inventory) + 1) # Recreate numbering

# ==========================================
# 5. Save Excel
# ==========================================
inventory.to_excel(OUTPUT_FILE, index=False)

print("\n" + "=" * 60)
print("Inventory Generated Successfully!")
print(f"Output File: {OUTPUT_FILE}")
print("=" * 60)