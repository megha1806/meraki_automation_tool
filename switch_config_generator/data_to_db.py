import pandas as pd
import psycopg2
import math

# 1. PostgreSQL Database Credentials
DB_PARAMS = {
    "dbname": "switch_config_generator",
    "user": "postgres",
    "password": "khyaThi@18",
    "host": "localhost",
    "port": "5432"
}

EXCEL_FILE = r"C:\Users\10091062\OneDrive - Dover Corporation\Desktop\Automation_Tool\switch_config_generator\Report_DIT_-_All_Network_Device_Report_including Model.xlsx"

# Helper function to insert and get ID, or return existing ID using Postgres syntax
def get_or_insert(cursor, table, match_cols, match_vals, insert_cols, insert_vals):
    if all(v is None for v in match_vals):
        return None
        
    # Postgres uses %s for parameter substitution, not ?
    conditions = " AND ".join([f"{col} = %s" if val is not None else f"{col} IS NULL" for col, val in zip(match_cols, match_vals)])
    select_vals = tuple(v for v in match_vals if v is not None)
    
    cursor.execute(f"SELECT id FROM {table} WHERE {conditions}", select_vals)
    result = cursor.fetchone()
    
    if result:
        return result[0]
    
    placeholders = ",".join(["%s"] * len(insert_vals))
    # Postgres allows RETURNING id to immediately grab the newly generated primary key
    cursor.execute(f"INSERT INTO {table} ({','.join(insert_cols)}) VALUES ({placeholders}) RETURNING id", insert_vals)
    return cursor.fetchone()[0]

def clean_val(val):
    if pd.isna(val) or val == 'NaN' or str(val).strip() == '':
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    return str(val).strip()

def process_data():
    # Connect to PostgreSQL
    conn = psycopg2.connect(**DB_PARAMS)
    cursor = conn.cursor()

    print("Loading Excel file...")
    temp_df = pd.read_excel(EXCEL_FILE, sheet_name='Sheet1')
    header_idx = temp_df[temp_df.eq('Segment').any(axis=1)].index[0]
    
    df = pd.read_excel(EXCEL_FILE, sheet_name='Sheet1', header=header_idx + 1)

    print(f"Processing {len(df)} rows. Normalizing data into PostgreSQL...")
    for index, row in df.iterrows():
        vendor_name = clean_val(row.get('Vendor'))
        machine_type = clean_val(row.get('Machine Type'))
        model_name = clean_val(row.get('Model'))
        
        segment_name = clean_val(row.get('Segment'))
        op_company = clean_val(row.get('OperatingCompany'))
        country = clean_val(row.get('Country'))
        state = clean_val(row.get('State'))
        city = clean_val(row.get('City'))
        
        provider = clean_val(row.get('SupportProvider'))
        contract = clean_val(row.get('SupportContract'))
        sla = clean_val(row.get('SupportSLA'))
        phone_web = clean_val(row.get('SupportPhoneWeb'))

        # 1. Hardware Hierarchy (Only insert if the primary name exists)
        vendor_id = get_or_insert(cursor, 'Vendor', ['name'], [vendor_name], ['name'], [vendor_name]) if vendor_name else None
        machine_type_id = get_or_insert(cursor, 'MachineType', ['name', 'vendor_id'], [machine_type, vendor_id], ['name', 'vendor_id'], [machine_type, vendor_id]) if machine_type else None
        model_id = get_or_insert(cursor, 'Model', ['name', 'machine_type_id'], [model_name, machine_type_id], ['name', 'machine_type_id'], [model_name, machine_type_id]) if model_name else None

        # 2. Organization & Location Hierarchy (Only insert if the primary name exists)
        segment_id = get_or_insert(cursor, 'Segment', ['name'], [segment_name], ['name'], [segment_name]) if segment_name else None
        op_company_id = get_or_insert(cursor, 'OperatingCompany', ['name', 'segment_id'], [op_company, segment_id], ['name', 'segment_id'], [op_company, segment_id]) if op_company else None
        
        location_id = None
        if country or state or city:
            location_id = get_or_insert(cursor, 'Location', ['country', 'state', 'city', 'op_company_id'], [country, state, city, op_company_id], ['country', 'state', 'city', 'op_company_id'], [country, state, city, op_company_id])

        # 3. Support Contracts (Only insert if at least one detail exists)
        contract_id = None
        if provider or contract or sla:
            contract_id = get_or_insert(cursor, 'SupportContract', ['provider', 'contract_name', 'sla'], [provider, contract, sla], ['provider', 'contract_name', 'sla', 'phone_web'], [provider, contract, sla, phone_web])

        # 4. Insert Network Device
        device_vals = (
            clean_val(row.get('Node Name')),
            clean_val(row.get('IP Address')),
            clean_val(row.get('NodeType')),
            clean_val(row.get('IOS Version')),
            clean_val(row.get('Serial Number')),
            clean_val(row.get('Service Tag')),
            clean_val(row.get('Status')),
            clean_val(row.get('SupportTermEndDate')),
            model_id,
            location_id,
            contract_id
        )
        
        cursor.execute('''
            INSERT INTO NetworkDevice 
            (node_name, ip_address, node_type, ios_version, serial_number, service_tag, status, support_term_end_date, model_id, location_id, support_contract_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', device_vals)

    # Commit all the transactions and close the connection
    conn.commit()
    cursor.close()
    conn.close()
    print("PostgreSQL Database built successfully!")

if __name__ == "__main__":
    process_data()