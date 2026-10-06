"""
Script to create DynamoDB tables and seed initial demo data in AWS.
Usage: python scripts/init_dynamodb.py
"""

import os
import sys
import time
from werkzeug.security import generate_password_hash

# Add parent directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from config import Config

def create_and_seed_tables():
    print(f"Connecting to AWS DynamoDB in region: {Config.AWS_REGION}...")
    
    try:
        import boto3
        from botocore.exceptions import ClientError
    except ImportError:
        print("Error: boto3 is not installed. Run 'pip install boto3'")
        return

    kwargs = {"region_name": Config.AWS_REGION}
    if Config.AWS_ACCESS_KEY_ID and Config.AWS_SECRET_ACCESS_KEY:
        kwargs["aws_access_key_id"] = Config.AWS_ACCESS_KEY_ID
        kwargs["aws_secret_access_key"] = Config.AWS_SECRET_ACCESS_KEY

    dynamodb = boto3.resource('dynamodb', **kwargs)
    client = dynamodb.meta.client

    # Table Specifications
    tables_spec = [
        {
            "TableName": Config.TABLE_PATIENTS,
            "KeySchema": [{'AttributeName': 'patient_id', 'KeyType': 'HASH'}],
            "AttributeDefinitions": [{'AttributeName': 'patient_id', 'AttributeType': 'S'}]
        },
        {
            "TableName": Config.TABLE_DOCTORS,
            "KeySchema": [{'AttributeName': 'doctor_id', 'KeyType': 'HASH'}],
            "AttributeDefinitions": [{'AttributeName': 'doctor_id', 'AttributeType': 'S'}]
        },
        {
            "TableName": Config.TABLE_APPOINTMENTS,
            "KeySchema": [{'AttributeName': 'appointment_id', 'KeyType': 'HASH'}],
            "AttributeDefinitions": [{'AttributeName': 'appointment_id', 'AttributeType': 'S'}]
        },
        {
            "TableName": Config.TABLE_MEDICAL_RECORDS,
            "KeySchema": [{'AttributeName': 'record_id', 'KeyType': 'HASH'}],
            "AttributeDefinitions": [{'AttributeName': 'record_id', 'AttributeType': 'S'}]
        },
        {
            "TableName": Config.TABLE_USERS,
            "KeySchema": [{'AttributeName': 'email', 'KeyType': 'HASH'}],
            "AttributeDefinitions": [{'AttributeName': 'email', 'AttributeType': 'S'}]
        }
    ]

    existing_tables = []
    try:
        existing_tables = client.list_tables().get('TableNames', [])
    except Exception as e:
        print(f"Note: Could not list tables ({e}). Checking tables individually.")

    for spec in tables_spec:
        table_name = spec["TableName"]
        if table_name in existing_tables:
            print(f"Table '{table_name}' already exists. Skipping creation.")
        else:
            print(f"Creating table '{table_name}'...")
            try:
                table = dynamodb.create_table(
                    TableName=table_name,
                    KeySchema=spec["KeySchema"],
                    AttributeDefinitions=spec["AttributeDefinitions"],
                    BillingMode='PAY_PER_REQUEST'
                )
                print(f"Waiting for '{table_name}' to become ACTIVE...")
                table.wait_until_exists()
                print(f"Table '{table_name}' created successfully.")
            except Exception as e:
                if "ResourceInUseException" in str(e):
                    print(f"Table '{table_name}' already exists. Skipping creation.")
                else:
                    print(f"Failed to create table '{table_name}': {e}")

    # Seed initial data
    print("\nSeeding initial demo data into DynamoDB...")

    now = time.strftime("%Y-%m-%d %H:%M:%S")

    admin_pw = generate_password_hash("admin123")
    doc_pw = generate_password_hash("doctor123")
    pat_pw = generate_password_hash("patient123")

    # Seed Users
    users_table = dynamodb.Table(Config.TABLE_USERS)
    users_data = [
        {
            "email": "admin@medtrack.com",
            "user_id": "ADM-1001",
            "role": "admin",
            "name": "System Administrator",
            "password_hash": admin_pw,
            "created_at": now
        },
        {
            "email": "sarah.jenkins@medtrack.com",
            "user_id": "DOC-2001",
            "role": "doctor",
            "name": "Dr. Sarah Jenkins",
            "password_hash": doc_pw,
            "created_at": now
        },
        {
            "email": "michael.chen@medtrack.com",
            "user_id": "DOC-2002",
            "role": "doctor",
            "name": "Dr. Michael Chen",
            "password_hash": doc_pw,
            "created_at": now
        },
        {
            "email": "john.doe@example.com",
            "user_id": "PAT-3001",
            "role": "patient",
            "name": "John Doe",
            "password_hash": pat_pw,
            "created_at": now
        },
        {
            "email": "jane.smith@example.com",
            "user_id": "PAT-3002",
            "role": "patient",
            "name": "Jane Smith",
            "password_hash": pat_pw,
            "created_at": now
        }
    ]

    for item in users_data:
        try:
            users_table.put_item(Item=item)
            print(f"Seeded user: {item['email']}")
        except Exception as e:
            print(f"Error seeding user {item['email']}: {e}")

    # Seed Doctors
    docs_table = dynamodb.Table(Config.TABLE_DOCTORS)
    docs_data = [
        {
            "doctor_id": "DOC-2001",
            "name": "Dr. Sarah Jenkins",
            "email": "sarah.jenkins@medtrack.com",
            "phone": "+1-555-0192",
            "specialization": "Cardiology",
            "password_hash": doc_pw,
            "created_at": now
        },
        {
            "doctor_id": "DOC-2002",
            "name": "Dr. Michael Chen",
            "email": "michael.chen@medtrack.com",
            "phone": "+1-555-0193",
            "specialization": "General Medicine",
            "password_hash": doc_pw,
            "created_at": now
        }
    ]
    for item in docs_data:
        try:
            docs_table.put_item(Item=item)
            print(f"Seeded doctor: {item['name']}")
        except Exception as e:
            print(f"Error seeding doctor {item['name']}: {e}")

    # Seed Patients
    pats_table = dynamodb.Table(Config.TABLE_PATIENTS)
    pats_data = [
        {
            "patient_id": "PAT-3001",
            "name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "+1-555-0101",
            "age": 42,
            "gender": "Male",
            "address": "123 Health Ave, Boston, MA",
            "password_hash": pat_pw,
            "created_at": now
        },
        {
            "patient_id": "PAT-3002",
            "name": "Jane Smith",
            "email": "jane.smith@example.com",
            "phone": "+1-555-0102",
            "age": 35,
            "gender": "Female",
            "address": "456 Wellness Blvd, Boston, MA",
            "password_hash": pat_pw,
            "created_at": now
        }
    ]
    for item in pats_data:
        try:
            pats_table.put_item(Item=item)
            print(f"Seeded patient: {item['name']}")
        except Exception as e:
            print(f"Error seeding patient {item['name']}: {e}")

    # Seed Appointments
    appts_table = dynamodb.Table(Config.TABLE_APPOINTMENTS)
    appts_data = [
        {
            "appointment_id": "APT-4001",
            "patient_id": "PAT-3001",
            "patient_name": "John Doe",
            "doctor_id": "DOC-2001",
            "doctor_name": "Dr. Sarah Jenkins",
            "doctor_specialization": "Cardiology",
            "appointment_date": "2026-10-15",
            "appointment_time": "10:30 AM",
            "reason": "Routine cardiac checkup and blood pressure monitoring.",
            "status": "Confirmed",
            "created_at": now
        },
        {
            "appointment_id": "APT-4002",
            "patient_id": "PAT-3002",
            "patient_name": "Jane Smith",
            "doctor_id": "DOC-2002",
            "doctor_name": "Dr. Michael Chen",
            "doctor_specialization": "General Medicine",
            "appointment_date": "2026-10-18",
            "appointment_time": "02:00 PM",
            "reason": "Annual physical wellness exam and flu vaccination.",
            "status": "Completed",
            "created_at": now
        }
    ]
    for item in appts_data:
        try:
            appts_table.put_item(Item=item)
            print(f"Seeded appointment: {item['appointment_id']}")
        except Exception as e:
            print(f"Error seeding appointment {item['appointment_id']}: {e}")

    # Seed Medical Records
    recs_table = dynamodb.Table(Config.TABLE_MEDICAL_RECORDS)
    recs_data = [
        {
            "record_id": "REC-5001",
            "patient_id": "PAT-3002",
            "patient_name": "Jane Smith",
            "doctor_id": "DOC-2002",
            "doctor_name": "Dr. Michael Chen",
            "appointment_id": "APT-4002",
            "diagnosis": "Mild Seasonal Allergies",
            "prescription": "Cetirizine 10mg once daily as needed.",
            "notes": "Patient advised to stay hydrated and avoid known airborne allergens.",
            "created_at": now
        }
    ]
    for item in recs_data:
        try:
            recs_table.put_item(Item=item)
            print(f"Seeded medical record: {item['record_id']}")
        except Exception as e:
            print(f"Error seeding record {item['record_id']}: {e}")

    print("\nDynamoDB setup and data seeding complete!")

if __name__ == "__main__":
    create_and_seed_tables()
