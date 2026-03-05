import sqlite3
import psycopg2
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# SQLite connection
sqlite_conn = sqlite3.connect('instance/inventory.db')
sqlite_cursor = sqlite_conn.cursor()

# PostgreSQL connection from .env
db_url = os.getenv('DATABASE_URL')
# Parse PostgreSQL URL
from urllib.parse import urlparse
result = urlparse(db_url)
pg_conn = psycopg2.connect(
    dbname=result.path[1:],
    user=result.username,
    password=result.password,
    host=result.hostname,
    port=result.port
)
pg_cursor = pg_conn.cursor()

print("Connected to both databases")

# Migrate server_inventory
print("\n=== Migrating Server Inventory ===")
sqlite_cursor.execute("SELECT * FROM server_inventory")
columns = [desc[0] for desc in sqlite_cursor.description]
rows = sqlite_cursor.fetchall()

print(f"Found {len(rows)} server records in SQLite")

for row in rows:
    # Convert row to dict
    record = dict(zip(columns, row))
    
    # Skip if already exists (by server_name)
    pg_cursor.execute("SELECT id FROM server_inventory WHERE server_name = %s", (record['server_name'],))
    if pg_cursor.fetchone():
        print(f"  Skipping {record['server_name']} (already exists)")
        continue
    
    # Insert into PostgreSQL
    insert_sql = """
        INSERT INTO server_inventory (
            server_name, business_unit, environment, operating_system, server_type,
            ip_address, location, application_name, application_owner, support,
            backup_type, backup_schedule, dr_required, build_date,
            db_end_of_support, criticality, compliance_status, cpu_cores, memory_gb,
            storage_gb, remarks, is_deleted
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    
    values = (
        record.get('server_name'),
        record.get('business_unit'),
        record.get('environment'),
        record.get('operating_system'),
        record.get('server_type'),
        record.get('ip_address'),
        record.get('location'),
        record.get('application_name'),
        record.get('application_owner'),
        record.get('support'),
        record.get('backup_type'),
        record.get('backup_schedule'),
        record.get('dr_required'),
        record.get('build_date'),
        record.get('warranty_expiry'), # Mapping old warranty_expiry to new db_end_of_support if migrating from SQLite
        record.get('criticality'),
        record.get('compliance_status'),
        record.get('cpu_cores'),
        record.get('memory_gb'),
        record.get('storage_gb'),
        record.get('remarks'),
        bool(record.get('is_deleted', 0))  # Convert to proper boolean
    )
    
    pg_cursor.execute(insert_sql, values)
    print(f"  Migrated: {record['server_name']}")

pg_conn.commit()
print(f"\n✓ Migrated {len(rows)} server records")

# Close connections
sqlite_conn.close()
pg_conn.close()

print("\n=== Migration Complete ===")
