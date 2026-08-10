import os
import shutil

# Network folder
SOURCE_FOLDER = r"\\dsvwditmeus1049.dover-global.net\sumft\MFT_Root\dbs\backup\ncm_show_dailybackups\Report"

# Local project folder
PROJECT_FOLDER = r"C:\Users\10091062\OneDrive - Dover Corporation\Desktop\Automation_Tool\Switch_Inventory"

DOWNLOAD_FOLDER = os.path.join(PROJECT_FOLDER, "downloads")

# Create downloads folder
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

# Get only Network Device Reports
network_reports = []

for file in os.listdir(SOURCE_FOLDER):
    if (
        file.endswith(".xlsx")
        and "All Network Device Report" in file
    ):
        full_path = os.path.join(SOURCE_FOLDER, file)
        network_reports.append(full_path)

if not network_reports:
    print("No Network Device Report found.")
    exit()

# Find latest report
latest_report = max(network_reports, key=os.path.getmtime)

# Destination
destination = os.path.join(
    DOWNLOAD_FOLDER,
    os.path.basename(latest_report)
)

# Copy report
shutil.copy2(latest_report, destination)

print("=" * 60)
print("Download Successful")
print("=" * 60)
print(f"Latest Report : {os.path.basename(latest_report)}")
print(f"Saved To      : {destination}")