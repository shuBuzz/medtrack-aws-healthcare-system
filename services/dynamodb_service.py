import os
import uuid
import logging
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config

logger = logging.getLogger(__name__)

# Lazy boto3 loading with local mock store fallback
_dynamodb_resource = None
_using_mock_mode = False
_mock_db = {
    "Users": {},           # email -> user dict
    "Patients": {},        # patient_id -> patient dict
    "Doctors": {},         # doctor_id -> doctor dict
    "Appointments": {},    # appointment_id -> appt dict
    "MedicalRecords": {}   # record_id -> record dict
}

def _init_default_mock_data():
    """Populate local in-memory mock store with default demo data."""
    if _mock_db["Users"]:
        return

    admin_pw = generate_password_hash("admin123")
    doc_pw = generate_password_hash("doctor123")
    pat_pw = generate_password_hash("patient123")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Demo Admin
    admin_id = "ADM-1001"
    _mock_db["Users"]["admin@medtrack.com"] = {
        "email": "admin@medtrack.com",
        "user_id": admin_id,
        "role": "admin",
        "name": "System Administrator",
        "password_hash": admin_pw,
        "created_at": now
    }

    # Demo Doctors
    doc1_id = "DOC-2001"
    doc2_id = "DOC-2002"

    _mock_db["Doctors"][doc1_id] = {
        "doctor_id": doc1_id,
        "name": "Dr. Sarah Jenkins",
        "email": "sarah.jenkins@medtrack.com",
        "phone": "+1-555-0192",
        "specialization": "Cardiology",
        "password_hash": doc_pw,
        "created_at": now
    }
    _mock_db["Users"]["sarah.jenkins@medtrack.com"] = {
        "email": "sarah.jenkins@medtrack.com",
        "user_id": doc1_id,
        "role": "doctor",
        "name": "Dr. Sarah Jenkins",
        "password_hash": doc_pw,
        "created_at": now
    }

    _mock_db["Doctors"][doc2_id] = {
        "doctor_id": doc2_id,
        "name": "Dr. Michael Chen",
        "email": "michael.chen@medtrack.com",
        "phone": "+1-555-0193",
        "specialization": "General Medicine",
        "password_hash": doc_pw,
        "created_at": now
    }
    _mock_db["Users"]["michael.chen@medtrack.com"] = {
        "email": "michael.chen@medtrack.com",
        "user_id": doc2_id,
        "role": "doctor",
        "name": "Dr. Michael Chen",
        "password_hash": doc_pw,
        "created_at": now
    }

    # Demo Patients
    pat1_id = "PAT-3001"
    pat2_id = "PAT-3002"

    _mock_db["Patients"][pat1_id] = {
        "patient_id": pat1_id,
        "name": "John Doe",
        "email": "john.doe@example.com",
        "phone": "+1-555-0101",
        "age": 42,
        "gender": "Male",
        "address": "123 Health Ave, Boston, MA",
        "password_hash": pat_pw,
        "created_at": now
    }
    _mock_db["Users"]["john.doe@example.com"] = {
        "email": "john.doe@example.com",
        "user_id": pat1_id,
        "role": "patient",
        "name": "John Doe",
        "password_hash": pat_pw,
        "created_at": now
    }

    _mock_db["Patients"][pat2_id] = {
        "patient_id": pat2_id,
        "name": "Jane Smith",
        "email": "jane.smith@example.com",
        "phone": "+1-555-0102",
        "age": 35,
        "gender": "Female",
        "address": "456 Wellness Blvd, Boston, MA",
        "password_hash": pat_pw,
        "created_at": now
    }
    _mock_db["Users"]["jane.smith@example.com"] = {
        "email": "jane.smith@example.com",
        "user_id": pat2_id,
        "role": "patient",
        "name": "Jane Smith",
        "password_hash": pat_pw,
        "created_at": now
    }

    # Demo Appointments
    apt1_id = "APT-4001"
    apt2_id = "APT-4002"

    _mock_db["Appointments"][apt1_id] = {
        "appointment_id": apt1_id,
        "patient_id": pat1_id,
        "patient_name": "John Doe",
        "doctor_id": doc1_id,
        "doctor_name": "Dr. Sarah Jenkins",
        "doctor_specialization": "Cardiology",
        "appointment_date": "2026-10-15",
        "appointment_time": "10:30 AM",
        "reason": "Routine cardiac checkup and blood pressure monitoring.",
        "status": "Confirmed",
        "created_at": now
    }

    _mock_db["Appointments"][apt2_id] = {
        "appointment_id": apt2_id,
        "patient_id": pat2_id,
        "patient_name": "Jane Smith",
        "doctor_id": doc2_id,
        "doctor_name": "Dr. Michael Chen",
        "doctor_specialization": "General Medicine",
        "appointment_date": "2026-10-18",
        "appointment_time": "02:00 PM",
        "reason": "Annual physical wellness exam and flu vaccination.",
        "status": "Completed",
        "created_at": now
    }

    # Demo Medical Record
    rec1_id = "REC-5001"
    _mock_db["MedicalRecords"][rec1_id] = {
        "record_id": rec1_id,
        "patient_id": pat2_id,
        "patient_name": "Jane Smith",
        "doctor_id": doc2_id,
        "doctor_name": "Dr. Michael Chen",
        "appointment_id": apt2_id,
        "diagnosis": "Mild Seasonal Allergies",
        "prescription": "Cetirizine 10mg once daily as needed.",
        "notes": "Patient advised to stay hydrated and avoid known airborne allergens.",
        "created_at": now
    }

from decimal import Decimal

def _convert_decimals(obj):
    """Recursively convert DynamoDB Decimal instances to standard Python int or float."""
    if isinstance(obj, list):
        return [_convert_decimals(i) for i in obj]
    elif isinstance(obj, dict):
        return {k: _convert_decimals(v) for k, v in obj.items()}
    elif isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    return obj

def get_dynamodb_resource():
    global _dynamodb_resource, _using_mock_mode
    if _dynamodb_resource is not None or _using_mock_mode:
        return _dynamodb_resource

    try:
        import boto3
        from botocore.exceptions import BotoCoreError, ClientError

        kwargs = {"region_name": Config.AWS_REGION}
        if Config.AWS_ACCESS_KEY_ID and Config.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_access_key_id"] = Config.AWS_ACCESS_KEY_ID
            kwargs["aws_secret_access_key"] = Config.AWS_SECRET_ACCESS_KEY

        resource = boto3.resource('dynamodb', **kwargs)
        
        # Test connection by verifying Patients table exists
        table = resource.Table(Config.TABLE_PATIENTS)
        table.load()

        _dynamodb_resource = resource
        _using_mock_mode = False
        logger.info(f"Successfully connected to AWS DynamoDB table '{Config.TABLE_PATIENTS}' in region {Config.AWS_REGION}")
        return _dynamodb_resource
    except Exception as e:
        logger.warning(f"AWS DynamoDB connection unavailable ({str(e)}). Using local demo mock mode.")
        _using_mock_mode = True
        _init_default_mock_data()
        return None

def is_mock_mode():
    get_dynamodb_resource()
    return _using_mock_mode

def _scan_table_all(table):
    """Scan all items with automatic pagination handling and Decimal conversion."""
    items = []
    res = table.scan()
    items.extend(res.get('Items', []))
    while 'LastEvaluatedKey' in res:
        res = table.scan(ExclusiveStartKey=res['LastEvaluatedKey'])
        items.extend(res.get('Items', []))
    return [_convert_decimals(item) for item in items]

# --------------------------------------------------------------------------
# USER / AUTH SERVICES
# --------------------------------------------------------------------------

def get_user_by_email(email):
    email = email.strip().lower()
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return _mock_db["Users"].get(email)

    try:
        table = resource.Table(Config.TABLE_USERS)
        res = table.get_item(Key={'email': email})
        item = res.get('Item')
        return _convert_decimals(item) if item else None
    except Exception as e:
        logger.error(f"Error fetching user by email {email}: {e}")
        return _mock_db["Users"].get(email)

def create_user(email, user_id, role, name, password_hash):
    email = email.strip().lower()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    item = {
        "email": email,
        "user_id": user_id,
        "role": role,
        "name": name,
        "password_hash": password_hash,
        "created_at": now
    }

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["Users"][email] = item
        return item

    try:
        table = resource.Table(Config.TABLE_USERS)
        table.put_item(Item=item)
        _mock_db["Users"][email] = item
        return item
    except Exception as e:
        logger.error(f"Error creating user {email}: {e}")
        _mock_db["Users"][email] = item
        return item

# --------------------------------------------------------------------------
# PATIENT SERVICES
# --------------------------------------------------------------------------

def get_all_patients():
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return list(_mock_db["Patients"].values())

    try:
        table = resource.Table(Config.TABLE_PATIENTS)
        return _scan_table_all(table)
    except Exception as e:
        logger.error(f"Error scanning patients: {e}")
        return list(_mock_db["Patients"].values())

def get_patient_by_id(patient_id):
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return _mock_db["Patients"].get(patient_id)

    try:
        table = resource.Table(Config.TABLE_PATIENTS)
        res = table.get_item(Key={'patient_id': patient_id})
        item = res.get('Item')
        return _convert_decimals(item) if item else None
    except Exception as e:
        logger.error(f"Error getting patient {patient_id}: {e}")
        return _mock_db["Patients"].get(patient_id)

def create_patient(name, email, phone, age, gender, address, password):
    email = email.strip().lower()
    patient_id = f"PAT-{uuid.uuid4().hex[:6].upper()}"
    password_hash = generate_password_hash(password)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    patient_item = {
        "patient_id": patient_id,
        "name": name,
        "email": email,
        "phone": phone,
        "age": int(age) if str(age).isdigit() else age,
        "gender": gender,
        "address": address,
        "password_hash": password_hash,
        "created_at": now
    }

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["Patients"][patient_id] = patient_item
        create_user(email, patient_id, "patient", name, password_hash)
        return patient_item

    try:
        table = resource.Table(Config.TABLE_PATIENTS)
        table.put_item(Item=patient_item)
        create_user(email, patient_id, "patient", name, password_hash)
        _mock_db["Patients"][patient_id] = patient_item
        return patient_item
    except Exception as e:
        logger.error(f"Error creating patient {patient_id}: {e}")
        _mock_db["Patients"][patient_id] = patient_item
        create_user(email, patient_id, "patient", name, password_hash)
        return patient_item

def update_patient_profile(patient_id, name, phone, age, gender, address):
    patient = get_patient_by_id(patient_id)
    if not patient:
        return None

    patient['name'] = name
    patient['phone'] = phone
    patient['age'] = int(age) if str(age).isdigit() else age
    patient['gender'] = gender
    patient['address'] = address

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["Patients"][patient_id] = patient
        return patient

    try:
        table = resource.Table(Config.TABLE_PATIENTS)
        table.put_item(Item=patient)
        _mock_db["Patients"][patient_id] = patient
        return patient
    except Exception as e:
        logger.error(f"Error updating patient profile {patient_id}: {e}")
        _mock_db["Patients"][patient_id] = patient
        return patient

# --------------------------------------------------------------------------
# DOCTOR SERVICES
# --------------------------------------------------------------------------

def get_all_doctors():
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return list(_mock_db["Doctors"].values())

    try:
        table = resource.Table(Config.TABLE_DOCTORS)
        return _scan_table_all(table)
    except Exception as e:
        logger.error(f"Error scanning doctors: {e}")
        return list(_mock_db["Doctors"].values())

def get_doctor_by_id(doctor_id):
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return _mock_db["Doctors"].get(doctor_id)

    try:
        table = resource.Table(Config.TABLE_DOCTORS)
        res = table.get_item(Key={'doctor_id': doctor_id})
        item = res.get('Item')
        return _convert_decimals(item) if item else None
    except Exception as e:
        logger.error(f"Error getting doctor {doctor_id}: {e}")
        return _mock_db["Doctors"].get(doctor_id)

def create_doctor(name, email, phone, specialization, password):
    email = email.strip().lower()
    doctor_id = f"DOC-{uuid.uuid4().hex[:6].upper()}"
    password_hash = generate_password_hash(password)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    doc_item = {
        "doctor_id": doctor_id,
        "name": name,
        "email": email,
        "phone": phone,
        "specialization": specialization,
        "password_hash": password_hash,
        "created_at": now
    }

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["Doctors"][doctor_id] = doc_item
        create_user(email, doctor_id, "doctor", name, password_hash)
        return doc_item

    try:
        table = resource.Table(Config.TABLE_DOCTORS)
        table.put_item(Item=doc_item)
        create_user(email, doctor_id, "doctor", name, password_hash)
        _mock_db["Doctors"][doctor_id] = doc_item
        return doc_item
    except Exception as e:
        logger.error(f"Error creating doctor {doctor_id}: {e}")
        _mock_db["Doctors"][doctor_id] = doc_item
        create_user(email, doctor_id, "doctor", name, password_hash)
        return doc_item

# --------------------------------------------------------------------------
# APPOINTMENT SERVICES
# --------------------------------------------------------------------------

def get_all_appointments():
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return sorted(list(_mock_db["Appointments"].values()), key=lambda x: x.get('created_at', ''), reverse=True)

    try:
        table = resource.Table(Config.TABLE_APPOINTMENTS)
        items = _scan_table_all(table)
        return sorted(items, key=lambda x: x.get('created_at', ''), reverse=True)
    except Exception as e:
        logger.error(f"Error scanning appointments: {e}")
        return sorted(list(_mock_db["Appointments"].values()), key=lambda x: x.get('created_at', ''), reverse=True)

def get_appointments_by_patient(patient_id):
    all_appts = get_all_appointments()
    return [a for a in all_appts if a.get('patient_id') == patient_id]

def get_appointments_by_doctor(doctor_id):
    all_appts = get_all_appointments()
    return [a for a in all_appts if a.get('doctor_id') == doctor_id]

def get_appointment_by_id(appointment_id):
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return _mock_db["Appointments"].get(appointment_id)

    try:
        table = resource.Table(Config.TABLE_APPOINTMENTS)
        res = table.get_item(Key={'appointment_id': appointment_id})
        item = res.get('Item')
        return _convert_decimals(item) if item else None
    except Exception as e:
        logger.error(f"Error getting appointment {appointment_id}: {e}")
        return _mock_db["Appointments"].get(appointment_id)

def create_appointment(patient_id, doctor_id, appointment_date, appointment_time, reason):
    patient = get_patient_by_id(patient_id)
    doctor = get_doctor_by_id(doctor_id)

    if not patient or not doctor:
        raise ValueError("Invalid Patient or Doctor ID")

    appointment_id = f"APT-{uuid.uuid4().hex[:6].upper()}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    appt_item = {
        "appointment_id": appointment_id,
        "patient_id": patient_id,
        "patient_name": patient.get('name', 'Unknown'),
        "doctor_id": doctor_id,
        "doctor_name": doctor.get('name', 'Unknown'),
        "doctor_specialization": doctor.get('specialization', 'General'),
        "appointment_date": appointment_date,
        "appointment_time": appointment_time,
        "reason": reason,
        "status": "Pending",
        "created_at": now
    }

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["Appointments"][appointment_id] = appt_item
        return appt_item

    try:
        table = resource.Table(Config.TABLE_APPOINTMENTS)
        table.put_item(Item=appt_item)
        _mock_db["Appointments"][appointment_id] = appt_item
        return appt_item
    except Exception as e:
        logger.error(f"Error creating appointment {appointment_id}: {e}")
        _mock_db["Appointments"][appointment_id] = appt_item
        return appt_item

def update_appointment_status(appointment_id, new_status):
    appt = get_appointment_by_id(appointment_id)
    if not appt:
        return None

    appt['status'] = new_status

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["Appointments"][appointment_id] = appt
        return appt

    try:
        table = resource.Table(Config.TABLE_APPOINTMENTS)
        table.put_item(Item=appt)
        _mock_db["Appointments"][appointment_id] = appt
        return appt
    except Exception as e:
        logger.error(f"Error updating appointment status {appointment_id}: {e}")
        _mock_db["Appointments"][appointment_id] = appt
        return appt

# --------------------------------------------------------------------------
# MEDICAL RECORD SERVICES
# --------------------------------------------------------------------------

def get_all_medical_records():
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return sorted(list(_mock_db["MedicalRecords"].values()), key=lambda x: x.get('created_at', ''), reverse=True)

    try:
        table = resource.Table(Config.TABLE_MEDICAL_RECORDS)
        items = _scan_table_all(table)
        return sorted(items, key=lambda x: x.get('created_at', ''), reverse=True)
    except Exception as e:
        logger.error(f"Error scanning medical records: {e}")
        return sorted(list(_mock_db["MedicalRecords"].values()), key=lambda x: x.get('created_at', ''), reverse=True)

def get_records_by_patient(patient_id):
    all_recs = get_all_medical_records()
    return [r for r in all_recs if r.get('patient_id') == patient_id]

def get_records_by_doctor(doctor_id):
    all_recs = get_all_medical_records()
    return [r for r in all_recs if r.get('doctor_id') == doctor_id]

def get_record_by_id(record_id):
    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        return _mock_db["MedicalRecords"].get(record_id)

    try:
        table = resource.Table(Config.TABLE_MEDICAL_RECORDS)
        res = table.get_item(Key={'record_id': record_id})
        item = res.get('Item')
        return _convert_decimals(item) if item else None
    except Exception as e:
        logger.error(f"Error getting medical record {record_id}: {e}")
        return _mock_db["MedicalRecords"].get(record_id)

def create_medical_record(patient_id, doctor_id, appointment_id, diagnosis, prescription, notes):
    patient = get_patient_by_id(patient_id)
    doctor = get_doctor_by_id(doctor_id)

    record_id = f"REC-{uuid.uuid4().hex[:6].upper()}"
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    rec_item = {
        "record_id": record_id,
        "patient_id": patient_id,
        "patient_name": patient.get('name', 'Unknown') if patient else 'Unknown',
        "doctor_id": doctor_id,
        "doctor_name": doctor.get('name', 'Unknown') if doctor else 'Unknown',
        "appointment_id": appointment_id,
        "diagnosis": diagnosis,
        "prescription": prescription,
        "notes": notes,
        "created_at": now
    }

    # Automatically mark appointment as Completed if appointment_id provided
    if appointment_id:
        update_appointment_status(appointment_id, "Completed")

    resource = get_dynamodb_resource()
    if is_mock_mode() or resource is None:
        _mock_db["MedicalRecords"][record_id] = rec_item
        return rec_item

    try:
        table = resource.Table(Config.TABLE_MEDICAL_RECORDS)
        table.put_item(Item=rec_item)
        _mock_db["MedicalRecords"][record_id] = rec_item
        return rec_item
    except Exception as e:
        logger.error(f"Error creating medical record {record_id}: {e}")
        _mock_db["MedicalRecords"][record_id] = rec_item
        return rec_item

# --------------------------------------------------------------------------
# SYSTEM STATISTICS
# --------------------------------------------------------------------------

def get_system_stats():
    patients = get_all_patients()
    doctors = get_all_doctors()
    appointments = get_all_appointments()
    records = get_all_medical_records()

    pending_appts = [a for a in appointments if a.get('status') == 'Pending']
    confirmed_appts = [a for a in appointments if a.get('status') == 'Confirmed']
    completed_appts = [a for a in appointments if a.get('status') == 'Completed']

    return {
        "total_patients": len(patients),
        "total_doctors": len(doctors),
        "total_appointments": len(appointments),
        "total_records": len(records),
        "pending_appointments": len(pending_appts),
        "confirmed_appointments": len(confirmed_appts),
        "completed_appointments": len(completed_appts),
        "is_mock_mode": is_mock_mode()
    }
