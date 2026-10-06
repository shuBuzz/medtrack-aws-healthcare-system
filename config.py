import os
from dotenv import load_dotenv

# Load environment variables from .env file if present
load_dotenv()

class Config:
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'medtrack_default_secret_key_change_me')
    ENV = os.getenv('FLASK_ENV', 'development')
    DEBUG = ENV == 'development'

    # AWS Configuration
    AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
    AWS_SNS_TOPIC_ARN = os.getenv('AWS_SNS_TOPIC_ARN', '')

    # Optional explicit credentials (for local dev if not using standard AWS credentials file / IAM role)
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', None)
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', None)

    # DynamoDB Table Names
    TABLE_PATIENTS = os.getenv('DYNAMODB_TABLE_PATIENTS', 'Patients')
    TABLE_DOCTORS = os.getenv('DYNAMODB_TABLE_DOCTORS', 'Doctors')
    TABLE_APPOINTMENTS = os.getenv('DYNAMODB_TABLE_APPOINTMENTS', 'Appointments')
    TABLE_MEDICAL_RECORDS = os.getenv('DYNAMODB_TABLE_MEDICAL_RECORDS', 'MedicalRecords')
    TABLE_USERS = os.getenv('DYNAMODB_TABLE_USERS', 'Users')
