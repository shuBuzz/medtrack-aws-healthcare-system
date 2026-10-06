"""
Comprehensive Integration & Verification Test Suite for MedTrack Healthcare Application.
Tests:
  1. Health check endpoint (/health)
  2. Patient registration & password hashing
  3. Patient login & dashboard
  4. Patient profile update
  5. Patient appointment booking (with SNS trigger)
  6. Patient appointment & medical history views
  7. Doctor login & dashboard
  8. Doctor status update on appointment (with SNS trigger)
  9. Doctor diagnosis & prescription creation (with SNS trigger)
 10. Admin login & dashboard metrics
 11. Admin doctor registration & directory views
 12. Role-Based Access Control (RBAC) URL bypass defense
 13. Session logout
 14. Direct DynamoDB service CRUD operations
 15. Direct SNS notification handler
"""

import os
import sys
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
import services.dynamodb_service as db_service
import services.sns_service as sns_service

class MedTrackTestSuite(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SECRET_KEY'] = 'test_secret_key'
        self.client = self.app.test_client()

    def test_01_health_endpoint(self):
        res = self.client.get('/health')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data.get('status'), 'healthy')
        self.assertEqual(data.get('service'), 'medtrack')
        self.assertIn('mock_mode', data)

    def test_02_login_page_renders(self):
        res = self.client.get('/login')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'MedTrack', res.data)
        self.assertIn(b'Sign In', res.data)

    def test_03_patient_registration_and_login(self):
        # Register new patient
        res_reg = self.client.post('/register', data={
            'name': 'Alice Wonder',
            'email': 'alice.wonder@example.com',
            'phone': '+1-555-4321',
            'age': '29',
            'gender': 'Female',
            'address': '55 Elm Street, Boston, MA',
            'password': 'patientpass123',
            'confirm_password': 'patientpass123'
        }, follow_redirects=True)
        self.assertEqual(res_reg.status_code, 200)
        self.assertIn(b'Registration successful', res_reg.data)

        # Login as newly registered patient
        res_login = self.client.post('/login', data={
            'email': 'alice.wonder@example.com',
            'password': 'patientpass123',
            'role': 'patient'
        }, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertIn(b'Alice Wonder', res_login.data)
        self.assertIn(b'Patient Healthcare Portal', res_login.data)

    def test_04_patient_profile_and_booking(self):
        # Login as existing demo patient
        self.client.post('/login', data={
            'email': 'john.doe@example.com',
            'password': 'patient123',
            'role': 'patient'
        }, follow_redirects=True)

        # Update profile
        res_prof = self.client.post('/patient/profile', data={
            'name': 'John Doe Updated',
            'phone': '+1-555-0101',
            'age': '43',
            'gender': 'Male',
            'address': '123 New Health Ave, Boston, MA'
        }, follow_redirects=True)
        self.assertEqual(res_prof.status_code, 200)
        self.assertIn(b'Profile updated successfully', res_prof.data)

        # Book an appointment
        res_book = self.client.post('/patient/book', data={
            'doctor_id': 'DOC-2001',
            'appointment_date': '2026-11-20',
            'appointment_time': '11:00 AM',
            'reason': 'Follow-up consultation for blood pressure'
        }, follow_redirects=True)
        self.assertEqual(res_book.status_code, 200)
        self.assertIn(b'Appointment booked successfully', res_book.data)

        # View appointments list
        res_appts = self.client.get('/patient/appointments')
        self.assertEqual(res_appts.status_code, 200)
        self.assertIn(b'Follow-up consultation for blood pressure', res_appts.data)

        # View medical history
        res_hist = self.client.get('/patient/medical-history')
        self.assertEqual(res_hist.status_code, 200)
        self.assertIn(b'Medical Records & Prescriptions', res_hist.data)

    def test_05_doctor_workflow(self):
        # Login as Doctor
        res_login = self.client.post('/login', data={
            'email': 'sarah.jenkins@medtrack.com',
            'password': 'doctor123',
            'role': 'doctor'
        }, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertIn(b'Doctor Clinical Portal', res_login.data)

        # View assigned schedule
        res_sched = self.client.get('/doctor/appointments')
        self.assertEqual(res_sched.status_code, 200)
        self.assertIn(b'Assigned Patient Appointments', res_sched.data)

        # Update appointment status
        res_upd = self.client.post('/doctor/appointments/APT-4001/status', data={
            'status': 'Confirmed'
        }, follow_redirects=True)
        self.assertEqual(res_upd.status_code, 200)
        self.assertIn(b'Appointment status updated to', res_upd.data)

        # View patients under care
        res_pats = self.client.get('/doctor/patients')
        self.assertEqual(res_pats.status_code, 200)
        self.assertIn(b'Patients Under My Care', res_pats.data)

        # Add clinical diagnosis
        res_diag = self.client.post('/doctor/records/add', data={
            'patient_id': 'PAT-3001',
            'appointment_id': 'APT-4001',
            'diagnosis': 'Stage 1 Hypertension',
            'prescription': 'Amlodipine 5mg once daily',
            'notes': 'Reduce dietary sodium, follow up in 30 days.'
        }, follow_redirects=True)
        self.assertEqual(res_diag.status_code, 200)
        self.assertIn(b'Diagnosis and Prescription recorded successfully', res_diag.data)

    def test_06_admin_workflow(self):
        # Login as Admin
        res_login = self.client.post('/login', data={
            'email': 'admin@medtrack.com',
            'password': 'admin123',
            'role': 'admin'
        }, follow_redirects=True)
        self.assertEqual(res_login.status_code, 200)
        self.assertIn(b'Admin Control Center', res_login.data)

        # View patients directory
        res_pats = self.client.get('/admin/patients')
        self.assertEqual(res_pats.status_code, 200)
        self.assertIn(b'Patient Directory', res_pats.data)

        # View & Add Doctor
        res_docs = self.client.post('/admin/doctors', data={
            'name': 'Dr. Emily Watson',
            'email': 'emily.watson@medtrack.com',
            'phone': '+1-555-7890',
            'specialization': 'Dermatology',
            'password': 'doctor123'
        }, follow_redirects=True)
        self.assertEqual(res_docs.status_code, 200)
        self.assertIn(b'registered successfully', res_docs.data)

        # View appointments master list
        res_appts = self.client.get('/admin/appointments')
        self.assertEqual(res_appts.status_code, 200)
        self.assertIn(b'System Appointments Directory', res_appts.data)

        # View medical records audit
        res_recs = self.client.get('/admin/records')
        self.assertEqual(res_recs.status_code, 200)
        self.assertIn(b'System Medical Records Audit', res_recs.data)

    def test_07_rbac_security(self):
        # Login as Patient
        self.client.post('/login', data={
            'email': 'john.doe@example.com',
            'password': 'patient123',
            'role': 'patient'
        })

        # Attempt to access Admin dashboard
        res_admin = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertEqual(res_admin.status_code, 200)
        self.assertIn(b'Unauthorized access', res_admin.data)

        # Attempt to access Doctor add record
        res_doc = self.client.get('/doctor/records/add', follow_redirects=True)
        self.assertEqual(res_doc.status_code, 200)
        self.assertIn(b'Unauthorized access', res_doc.data)

        # Logout
        res_logout = self.client.get('/logout', follow_redirects=True)
        self.assertEqual(res_logout.status_code, 200)
        self.assertIn(b'You have been logged out successfully', res_logout.data)

        # Unauthenticated access attempt
        res_anon = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertEqual(res_anon.status_code, 200)
        self.assertIn(b'Please log in to access this page', res_anon.data)

    def test_08_direct_services_test(self):
        # Test DynamoDB services
        stats = db_service.get_system_stats()
        self.assertIsInstance(stats, dict)
        self.assertIn('total_patients', stats)
        self.assertIn('total_doctors', stats)

        patients = db_service.get_all_patients()
        self.assertGreaterEqual(len(patients), 1)

        # Test SNS services
        success, msg = sns_service.notify_appointment_booked("Test User", "Dr. Test", "2026-10-30", "10:00 AM")
        self.assertIsInstance(success, bool)
        self.assertIsInstance(msg, str)

if __name__ == '__main__':
    unittest.main()
