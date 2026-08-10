import pandas as pd
import os

# ---------------------------------------------------
# Paths
# ---------------------------------------------------
PROJECT_FOLDER = r"C:\Users\10091062\OneDrive - Dover Corporation\Desktop\Automation_Tool\Switch_Inventory"

DOWNLOAD_FOLDER = os.path.join(
    PROJECT_FOLDER,
    "downloads"
)

OUTPUT_FILE = os.path.join(
    PROJECT_FOLDER,
    "reports",
    "Switch_Inventory.xlsx"
)

# ---------------------------------------------------
# Find latest SolarWinds Network Device Report
# ---------------------------------------------------
excel_files = [
    os.path.join(DOWNLOAD_FOLDER, f)
    for f in os.listdir(DOWNLOAD_FOLDER)
    if "Network Device Report" in f
]

if not excel_files:
    raise FileNotFoundError(
        "No Network Device Report Excel file found"
    )

latest_excel = max(
    excel_files,
    key=os.path.getmtime
)

print("\nReading:")
print(latest_excel)

# ---------------------------------------------------
# Read Excel
# Header is row 3
# ---------------------------------------------------
df = pd.read_excel(
    latest_excel,
    header=2
)

# ---------------------------------------------------
# Clean column names
# ---------------------------------------------------
df.columns = (
    df.columns
    .astype(str)
    .str.strip()
)

print("\nAvailable Columns:")
print(df.columns.tolist())

# ---------------------------------------------------
# Remove completely empty rows
# ---------------------------------------------------
df = df.dropna(
    how="all"
)

# ---------------------------------------------------
# Clean important columns
# ---------------------------------------------------
for col in [
    "Node Name",
    "NodeType",
    "IP Address",
    "Machine Type",
    "Service Tag",
    "IOS Version",
    "Status"
]:
    if col in df.columns:
        df[col] = (
            df[col]
            .fillna("")
            .astype(str)
            .str.strip()
        )

# ---------------------------------------------------
# Remove rows without hostname
# ---------------------------------------------------
df = df[
    df["Node Name"] != ""
]

# ---------------------------------------------------
# Filter Switches only
# ---------------------------------------------------
switches = df[
    df["NodeType"]
    .str.contains(
        "Switch",
        case=False,
        na=False
    )
]

# ---------------------------------------------------
# Remove Meraki Dashboard / virtual devices
# ---------------------------------------------------
switches = switches[
    ~switches["NodeType"]
    .str.contains(
        "Meraki",
        case=False,
        na=False
    )
]

# Remove rows without IP
switches = switches[
    switches["IP Address"] != ""
]

print(
    "\nSwitch Count:",
    len(switches)
)

# ---------------------------------------------------
# Create Inventory Report
# ---------------------------------------------------

# FIX: Reset the index so Pandas maps the extracted series correctly to the new DataFrame
switches = switches.reset_index(drop=True)

inventory = pd.DataFrame()

# Number
inventory["#"] = range(
    1,
    len(switches) + 1
)

# Hostname
inventory["Hostname"] = (
    switches["Node Name"]
)

# Switch Type
inventory["Switch Type"] = (
    switches["NodeType"]
)

# IP Address
inventory["IP Address"] = (
    switches["IP Address"]
)

# Model
inventory["Model"] = (
    switches["Machine Type"]
)

# Serial Number
inventory["Serial Number"] = (
    switches["Service Tag"]
)

# Software Version
inventory["SW Version"] = (
    switches["IOS Version"]
    .replace(
        "nan",
        ""
    )
    .str.split(",")
    .str[0]
    .str.strip()
)

# Status
inventory["Status"] = (
    switches["Status"]
)

# ---------------------------------------------------
# Final cleanup
# ---------------------------------------------------
inventory = inventory[
    inventory["Hostname"].str.strip() != ""
]

inventory.reset_index(
    drop=True,
    inplace=True
)

# Recreate numbering after cleanup
inventory["#"] = range(
    1,
    len(inventory) + 1
)

# ---------------------------------------------------
# Save Excel
# ---------------------------------------------------
os.makedirs(
    os.path.dirname(OUTPUT_FILE),
    exist_ok=True
)

inventory.to_excel(
    OUTPUT_FILE,
    index=False
)

print("\nCompleted Successfully")
print(
    "Generated File:"
)
print(
    OUTPUT_FILE
)