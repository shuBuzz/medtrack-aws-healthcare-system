from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.auth import role_required
from services.dynamodb_service import (
    get_doctor_by_id, get_appointments_by_doctor, update_appointment_status,
    get_records_by_doctor, create_medical_record, get_patient_by_id,
    get_all_patients, is_mock_mode
)
from services.sns_service import notify_appointment_status_change, notify_medical_record_created

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

@doctor_bp.route('/dashboard')
@role_required('doctor')
def dashboard():
    doctor_id = session.get('user_id')
    doctor = get_doctor_by_id(doctor_id)
    appointments = get_appointments_by_doctor(doctor_id)
    records = get_records_by_doctor(doctor_id)

    pending_appts = [a for a in appointments if a.get('status') == 'Pending']
    confirmed_appts = [a for a in appointments if a.get('status') == 'Confirmed']

    stats = {
        'total_appointments': len(appointments),
        'pending_appointments': len(pending_appts),
        'confirmed_appointments': len(confirmed_appts),
        'total_records': len(records),
        'is_mock_mode': is_mock_mode()
    }

    return render_template('doctor/dashboard.html',
                           doctor=doctor,
                           stats=stats,
                           appointments=appointments[:5],
                           records=records[:5])

@doctor_bp.route('/appointments')
@role_required('doctor')
def appointments():
    doctor_id = session.get('user_id')
    appt_list = get_appointments_by_doctor(doctor_id)
    return render_template('doctor/appointments.html', appointments=appt_list)

@doctor_bp.route('/appointments/<appointment_id>/status', methods=['POST'])
@role_required('doctor')
def update_status(appointment_id):
    doctor_id = session.get('user_id')
    new_status = request.form.get('status', '').strip()

    if new_status in ['Confirmed', 'Completed', 'Cancelled']:
        appt = update_appointment_status(appointment_id, new_status)
        if appt:
            flash(f"Appointment status updated to '{new_status}'.", 'success')
            # Trigger SNS notification
            notify_appointment_status_change(
                patient_name=appt.get('patient_name', 'Patient'),
                doctor_name=appt.get('doctor_name', 'Doctor'),
                appt_date=appt.get('appointment_date', ''),
                new_status=new_status
            )
        else:
            flash("Appointment not found.", 'danger')
    else:
        flash("Invalid status choice.", 'danger')

    return redirect(url_for('doctor.appointments'))

@doctor_bp.route('/patients')
@role_required('doctor')
def patients():
    doctor_id = session.get('user_id')
    appointments = get_appointments_by_doctor(doctor_id)

    patient_ids = list(set([a.get('patient_id') for a in appointments if a.get('patient_id')]))
    patient_list = []
    for pid in patient_ids:
        p = get_patient_by_id(pid)
        if p:
            patient_list.append(p)

    return render_template('doctor/patients.html', patients=patient_list)

@doctor_bp.route('/records/add', methods=['GET', 'POST'])
@role_required('doctor')
def add_record():
    doctor_id = session.get('user_id')
    doctor = get_doctor_by_id(doctor_id)
    appointments = get_appointments_by_doctor(doctor_id)

    # Pre-select appointment if passed via query parameter
    selected_appt_id = request.args.get('appointment_id', '').strip()

    if request.method == 'POST':
        patient_id = request.form.get('patient_id', '').strip()
        appointment_id = request.form.get('appointment_id', '').strip()
        diagnosis = request.form.get('diagnosis', '').strip()
        prescription = request.form.get('prescription', '').strip()
        notes = request.form.get('notes', '').strip()

        if not all([patient_id, diagnosis, prescription]):
            flash('Patient, Diagnosis, and Prescription fields are required.', 'danger')
        else:
            try:
                rec = create_medical_record(patient_id, doctor_id, appointment_id, diagnosis, prescription, notes)
                patient = get_patient_by_id(patient_id)
                patient_name = patient.get('name', 'Patient') if patient else 'Patient'
                doctor_name = doctor.get('name', 'Doctor') if doctor else 'Doctor'

                # Trigger notification
                success, sns_msg = notify_medical_record_created(patient_name, doctor_name, diagnosis)

                flash(f"Diagnosis and Prescription recorded successfully! ({sns_msg})", 'success')
                return redirect(url_for('doctor.dashboard'))
            except Exception as e:
                flash(f"Error adding medical record: {str(e)}", 'danger')

    all_patients = get_all_patients()
    return render_template('doctor/add_record.html',
                           appointments=appointments,
                           patients=all_patients,
                           selected_appt_id=selected_appt_id)
