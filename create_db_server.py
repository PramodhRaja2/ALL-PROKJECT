import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import os
from dotenv import load_dotenv

load_dotenv()

# Parse the URL to get base connection info (ignoring the db name)
# This is a bit hacky for the script but works for standard connection strings
# Assumes format: postgresql://user:password@host/dbname
db_url = os.getenv('DATABASE_URL')
if not db_url:
    print("DATABASE_URL not set")
    exit(1)

# Extract parts
try:
    from urllib.parse import urlparse
    result = urlparse(db_url)
    username = result.username
    password = result.password
    database = result.path[1:] # remove leading /
    hostname = result.hostname
except Exception as e:
    print(f"Error parsing URL: {e}")
    exit(1)

print(f"Attempting to connect to postgres to create {database}...")

try:
    con = psycopg2.connect(
        dbname='postgres', 
        user=username, 
        host=hostname, 
        password=password
    )
    con.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = con.cursor()
    
    # Check if exists
    cursor.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = '{database}'")
    exists = cursor.fetchone()
    if not exists:
        cursor.execute(f'CREATE DATABASE {database}')
        print(f"Database {database} created successfully.")
    else:
        print(f"Database {database} already exists.")
        
    cursor.close()
    con.close()
except Exception as e:
    print(f"Failed to create database: {e}")
    print("Please ensure your .env has correct credentials and PostgreSQL is running.")
