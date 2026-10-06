from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash
from services.dynamodb_service import get_user_by_email, create_patient

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/')
def index():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif role == 'doctor':
            return redirect(url_for('doctor.dashboard'))
        elif role == 'patient':
            return redirect(url_for('patient.dashboard'))
    return redirect(url_for('auth.login'))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        selected_role = request.form.get('role', 'patient').strip()

        if not email or not password:
            flash('Please enter both email and password.', 'danger')
            return render_template('login.html', selected_role=selected_role, email=email)

        user = get_user_by_email(email)

        if not user:
            flash('Invalid email address or user not found.', 'danger')
            return render_template('login.html', selected_role=selected_role, email=email)

        if user.get('role') != selected_role:
            flash(f"Account exists, but role is '{user.get('role').upper()}', not '{selected_role.upper()}'. Please select the correct role.", 'warning')
            return render_template('login.html', selected_role=selected_role, email=email)

        if not check_password_hash(user.get('password_hash', ''), password):
            flash('Invalid password. Please try again.', 'danger')
            return render_template('login.html', selected_role=selected_role, email=email)

        # Successful Login
        session.clear()
        session['user_id'] = user.get('user_id')
        session['email'] = user.get('email')
        session['role'] = user.get('role')
        session['name'] = user.get('name')

        flash(f"Welcome back, {user.get('name')}!", 'success')

        if selected_role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif selected_role == 'doctor':
            return redirect(url_for('doctor.dashboard'))
        else:
            return redirect(url_for('patient.dashboard'))

    return render_template('login.html', selected_role='patient')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('auth.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        age = request.form.get('age', '').strip()
        gender = request.form.get('gender', '').strip()
        address = request.form.get('address', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        # Input Validation
        if not all([name, email, phone, age, gender, address, password]):
            flash('All fields are required for patient registration.', 'danger')
            return render_template('register.html', form_data=request.form)

        if password != confirm_password:
            flash('Passwords do not match. Please try again.', 'danger')
            return render_template('register.html', form_data=request.form)

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html', form_data=request.form)

        # Check existing email
        existing_user = get_user_by_email(email)
        if existing_user:
            flash('An account with this email address already exists. Please log in.', 'warning')
            return redirect(url_for('auth.login'))

        # Create patient
        try:
            patient = create_patient(name, email, phone, age, gender, address, password)
            flash('Registration successful! You can now log in with your credentials.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            flash(f'Error creating patient account: {str(e)}', 'danger')
            return render_template('register.html', form_data=request.form)

    return render_template('register.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))
