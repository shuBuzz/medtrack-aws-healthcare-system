from flask import Blueprint, render_template, request, redirect, url_for, flash
from utils.auth import role_required
from services.dynamodb_service import (
    get_system_stats, get_all_patients, get_all_doctors, create_doctor,
    get_all_appointments, update_appointment_status, get_all_medical_records,
    get_user_by_email
)
from services.sns_service import notify_appointment_status_change

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@role_required('admin')
def dashboard():
    stats = get_system_stats()
    recent_appts = get_all_appointments()[:5]
    return render_template('admin/dashboard.html', stats=stats, recent_appts=recent_appts)

@admin_bp.route('/patients')
@role_required('admin')
def patients():
    patient_list = get_all_patients()
    return render_template('admin/patients.html', patients=patient_list)

@admin_bp.route('/doctors', methods=['GET', 'POST'])
@role_required('admin')
def doctors():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        specialization = request.form.get('specialization', '').strip()
        password = request.form.get('password', '').strip()

        if not all([name, email, phone, specialization, password]):
            flash('All fields are required to register a doctor.', 'danger')
        elif get_user_by_email(email):
            flash('A user account with this email already exists.', 'warning')
        else:
            try:
                create_doctor(name, email, phone, specialization, password)
                flash(f'Doctor {name} ({specialization}) registered successfully!', 'success')
                return redirect(url_for('admin.doctors'))
            except Exception as e:
                flash(f'Error registering doctor: {str(e)}', 'danger')

    doctor_list = get_all_doctors()
    return render_template('admin/doctors.html', doctors=doctor_list)

@admin_bp.route('/appointments')
@role_required('admin')
def appointments():
    appt_list = get_all_appointments()
    return render_template('admin/appointments.html', appointments=appt_list)

@admin_bp.route('/appointments/<appointment_id>/status', methods=['POST'])
@role_required('admin')
def update_status(appointment_id):
    new_status = request.form.get('status', '').strip()
    if new_status in ['Confirmed', 'Completed', 'Cancelled']:
        appt = update_appointment_status(appointment_id, new_status)
        if appt:
            flash(f"Appointment {appointment_id} status updated to '{new_status}'.", 'success')
            # Trigger notification
            notify_appointment_status_change(
                patient_name=appt.get('patient_name', 'Patient'),
                doctor_name=appt.get('doctor_name', 'Doctor'),
                appt_date=appt.get('appointment_date', ''),
                new_status=new_status
            )
        else:
            flash(f"Appointment {appointment_id} not found.", 'danger')
    else:
        flash("Invalid appointment status selected.", 'danger')

    return redirect(url_for('admin.appointments'))

@admin_bp.route('/records')
@role_required('admin')
def records():
    record_list = get_all_medical_records()
    return render_template('admin/records.html', records=record_list)
