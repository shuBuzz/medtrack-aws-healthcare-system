from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.auth import role_required
from services.dynamodb_service import (
    get_patient_by_id, update_patient_profile, get_all_doctors,
    get_appointments_by_patient, create_appointment, get_records_by_patient,
    is_mock_mode
)
from services.sns_service import notify_appointment_booked

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')

@patient_bp.route('/dashboard')
@role_required('patient')
def dashboard():
    patient_id = session.get('user_id')
    patient = get_patient_by_id(patient_id)
    appointments = get_appointments_by_patient(patient_id)
    records = get_records_by_patient(patient_id)

    upcoming_appts = [a for a in appointments if a.get('status') in ['Pending', 'Confirmed']]
    past_appts = [a for a in appointments if a.get('status') in ['Completed', 'Cancelled']]

    stats = {
        'total_appointments': len(appointments),
        'upcoming_appointments': len(upcoming_appts),
        'total_records': len(records),
        'is_mock_mode': is_mock_mode()
    }

    return render_template('patient/dashboard.html',
                           patient=patient,
                           stats=stats,
                           upcoming_appts=upcoming_appts[:5],
                           records=records[:5])

@patient_bp.route('/profile', methods=['GET', 'POST'])
@role_required('patient')
def profile():
    patient_id = session.get('user_id')

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        age = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()
        address = request.form.get('address', '').strip()

        if not all([name, phone, age, gender, address]):
            flash('All profile fields are required.', 'danger')
        else:
            updated = update_patient_profile(patient_id, name, phone, age, gender, address)
            if updated:
                session['name'] = name
                flash('Profile updated successfully!', 'success')
            else:
                flash('Failed to update profile.', 'danger')

    patient = get_patient_by_id(patient_id)
    return render_template('patient/profile.html', patient=patient)

@patient_bp.route('/book', methods=['GET', 'POST'])
@role_required('patient')
def book():
    patient_id = session.get('user_id')
    patient = get_patient_by_id(patient_id)
    doctors = get_all_doctors()

    if request.method == 'POST':
        doctor_id = request.form.get('doctor_id', '').strip()
        appointment_date = request.form.get('appointment_date', '').strip()
        appointment_time = request.form.get('appointment_time', '').strip()
        reason = request.form.get('reason', '').strip()

        if not all([doctor_id, appointment_date, appointment_time, reason]):
            flash('Please fill out all booking fields.', 'danger')
        else:
            try:
                appt = create_appointment(patient_id, doctor_id, appointment_date, appointment_time, reason)
                doctor_name = appt.get('doctor_name', 'Doctor')
                patient_name = patient.get('name', 'Patient') if patient else session.get('name')

                # Trigger SNS notification
                success, sns_msg = notify_appointment_booked(patient_name, doctor_name, appointment_date, appointment_time)

                flash(f"Appointment booked successfully with {doctor_name} for {appointment_date} at {appointment_time}! ({sns_msg})", 'success')
                return redirect(url_for('patient.appointments'))
            except Exception as e:
                flash(f"Error booking appointment: {str(e)}", 'danger')

    return render_template('patient/book.html', doctors=doctors, patient=patient)

@patient_bp.route('/appointments')
@role_required('patient')
def appointments():
    patient_id = session.get('user_id')
    appt_list = get_appointments_by_patient(patient_id)
    return render_template('patient/appointments.html', appointments=appt_list)

@patient_bp.route('/medical-history')
@role_required('patient')
def medical_history():
    patient_id = session.get('user_id')
    records = get_records_by_patient(patient_id)
    return render_template('patient/medical_history.html', records=records)
