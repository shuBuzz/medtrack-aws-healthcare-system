# MedTrack – Test Scenarios & Quality Verification Guide

This document outlines the test cases and manual verification scenarios for the **MedTrack Healthcare Management System**.

---

## Pre-requisites
1. Ensure the Flask application is running locally (`python app.py` on `http://127.0.0.1:5000`).
2. Alternatively, verify on the deployed AWS EC2 instance URL.

---

## Test Cases

### TC-01: Patient Self-Registration
- **Target Page**: `/register`
- **Steps**:
  1. Navigate to `/register`.
  2. Fill out all required fields: Name, Email, Phone, Age, Gender, Address, Password, Confirm Password.
  3. Click **Register Account**.
- **Expected Result**: User is redirected to `/login` with a green success message: *"Registration successful! You can now log in with your credentials."*

---

### TC-02: Patient Login
- **Target Page**: `/login`
- **Steps**:
  1. Click the **Patient** tab on the login form.
  2. Input registered email (`john.doe@example.com`) and password (`patient123`).
  3. Click **Sign In**.
- **Expected Result**: Successfully redirected to `/patient/dashboard`. Navigation sidebar displays Patient options (*Dashboard, Book Appointment, My Appointments, Medical History, My Profile*).

---

### TC-03: Doctor Login
- **Target Page**: `/login`
- **Steps**:
  1. Select the **Doctor** tab.
  2. Enter `sarah.jenkins@medtrack.com` and password `doctor123`.
  3. Click **Sign In**.
- **Expected Result**: Successfully redirected to `/doctor/dashboard`. Sidebar displays Doctor options (*Dashboard, Assigned Schedule, My Patients, Add Diagnosis*).

---

### TC-04: Admin Login
- **Target Page**: `/login`
- **Steps**:
  1. Select the **Admin** tab.
  2. Enter `admin@medtrack.com` and password `admin123`.
  3. Click **Sign In**.
- **Expected Result**: Redirected to `/admin/dashboard`. Full system KPI stat cards (Total Patients, Doctors, Appointments, Records) and system status banner displayed.

---

### TC-05: Appointment Booking (Patient)
- **Target Page**: `/patient/book`
- **Steps**:
  1. Log in as Patient (`john.doe@example.com`).
  2. Select Doctor (`Dr. Sarah Jenkins`), Pick a future Date, Time Slot (`10:00 AM`), and Reason (*"Chest pain evaluation"*).
  3. Click **Submit Appointment Request**.
- **Expected Result**: Appointment saved with status `Pending`. Success alert displayed containing SNS notification status.

---

### TC-06: Appointment Viewing & Status Management
- **Target Page**: `/doctor/appointments` / `/admin/appointments`
- **Steps**:
  1. Log in as Doctor or Admin.
  2. Locate the appointment created in TC-05.
  3. Change status dropdown to `Confirmed` and click **Update**.
- **Expected Result**: Appointment status badge updates from `Pending` to `Confirmed`. SNS alert triggered.

---

### TC-07: Doctor Diagnosis & Prescription Entry
- **Target Page**: `/doctor/records/add`
- **Steps**:
  1. Log in as Doctor (`sarah.jenkins@medtrack.com`).
  2. Click **Add Diagnosis**.
  3. Select Patient (`John Doe`), enter Diagnosis (*"Mild Angina"*), Prescription (*"Nitroglycerin sublingual as needed"*), and Notes.
  4. Click **Save Diagnosis & Send Notification**.
- **Expected Result**: Medical record created, associated appointment marked as `Completed`, and patient notification fired.

---

### TC-08: Patient Medical History Review
- **Target Page**: `/patient/medical-history`
- **Steps**:
  1. Log in as Patient (`john.doe@example.com`).
  2. Navigate to **Medical History**.
- **Expected Result**: Diagnosis (*Mild Angina*) and prescription details recorded in TC-07 are displayed in the medical history table.

---

### TC-09: Amazon SNS Notification Fallback Test
- **Steps**:
  1. Run application without `AWS_SNS_TOPIC_ARN` set in environment.
  2. Perform TC-05 or TC-07.
- **Expected Result**: The UI does **not** crash. A simulated notification message is logged in the console and displayed in the flash alert (*"Notification simulated locally"*).

---

### TC-10: Role-Based Access Control (RBAC) URL Security
- **Steps**:
  1. Log in as Patient (`john.doe@example.com`).
  2. Manually enter `/admin/dashboard` or `/doctor/dashboard` in the browser address bar.
- **Expected Result**: Access denied. Red error alert displayed (*"Unauthorized access"*), and patient redirected back to `/patient/dashboard`.

---

### TC-11: DynamoDB Data Persistence Test
- **Steps**:
  1. Ensure AWS credentials and DynamoDB tables are configured.
  2. Create a new patient or appointment.
  3. Restart Flask application or test via AWS DynamoDB Console scan.
- **Expected Result**: Data persists across application restarts in Amazon DynamoDB.

---

### TC-12: Session Logout
- **Steps**:
  1. Click **Sign Out** in the sidebar.
- **Expected Result**: Session cleared. User redirected to `/login` with an informational message.
