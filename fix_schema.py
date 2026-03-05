import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

def fix_schema():
    db_url = os.getenv('DATABASE_URL')
    if not db_url:
        print("DATABASE_URL not found in .env")
        return

    print("Connecting to database to fix schema...")
    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()

        # List of new columns and their types
        new_columns = [
            ("database_name", "VARCHAR(255)"),
            ("os_version", "VARCHAR(100)"),
            ("postgresql_version", "VARCHAR(100)"),
            ("application_ciid", "VARCHAR(255)"),
            ("bu_owners", "VARCHAR(255)"),
            ("subscription", "VARCHAR(255)"),
            ("rg_group", "VARCHAR(255)"),
            ("db_count", "INTEGER"),
            ("backup_tool", "VARCHAR(100)"),
            ("replication", "VARCHAR(255)"),
            ("request_id", "VARCHAR(100)"),
            ("db_end_of_support", "DATE")
        ]

        for col_name, col_type in new_columns:
            try:
                # Add column if it doesn't exist
                cur.execute(f"ALTER TABLE server_inventory ADD COLUMN IF NOT EXISTS {col_name} {col_type};")
                print(f"  Checked/Added column: {col_name}")
            except Exception as e:
                print(f"  Error adding column {col_name}: {e}")
                conn.rollback()
                continue
        
        conn.commit()
        cur.close()
        conn.close()
        print("\n✓ Schema fix completed successfully!")

    except Exception as e:
        print(f"Failed to connect or update database: {e}")

if __name__ == "__main__":
    fix_schema()
