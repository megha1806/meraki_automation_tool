# import os

# SOURCE_FOLDER = r"\\dsvwditmeus1049.dover-global.net\sumft\MFT_Root\dbs\backup\ncm_show_dailybackups\Report"

# try:
#     files = os.listdir(SOURCE_FOLDER)

#     print("Connected successfully!\n")

#     for f in files:
#         print(f)

# except Exception as e:
#     print(e)

from netmiko import ConnectHandler
from getpass import getpass

username = input("Username: ")
password = getpass("Password: ")

device = {
    "device_type": "cisco_ios",
    "host": "172.16.220.2",   # <-- Replace with one switch IP
    "username": username,
    "password": password,
}

try:
    print("Connecting...")

    conn = ConnectHandler(**device)

    print("Connected!")

    output = conn.send_command("show version")

    print(output)

    conn.disconnect()

except Exception as e:
    print(e)