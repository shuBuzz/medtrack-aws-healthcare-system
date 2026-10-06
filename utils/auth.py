from functools import wraps
from flask import session, redirect, url_for, flash, request

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*allowed_roles):
    """
    Decorator to restrict route access by role(s).
    Usage: @role_required('admin') or @role_required('admin', 'doctor')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))

            user_role = session.get('role')
            if user_role not in allowed_roles:
                flash('Unauthorized access: You do not have permission to access that resource.', 'danger')

                # Redirect user to their appropriate role dashboard
                if user_role == 'admin':
                    return redirect(url_for('admin.dashboard'))
                elif user_role == 'doctor':
                    return redirect(url_for('doctor.dashboard'))
                elif user_role == 'patient':
                    return redirect(url_for('patient.dashboard'))
                else:
                    session.clear()
                    return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_current_user():
    if 'user_id' in session:
        return {
            'user_id': session.get('user_id'),
            'email': session.get('email'),
            'name': session.get('name'),
            'role': session.get('role')
        }
    return None
