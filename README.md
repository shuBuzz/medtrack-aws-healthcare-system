# MedTrack – AWS Cloud-Enabled Healthcare Management System

MedTrack is a lightweight, secure, and production-ready healthcare management web application built with **Python (Flask)**, pure **HTML5/CSS3** (no frontend frameworks), and integrated with core **AWS Cloud Services** (**Amazon DynamoDB**, **Amazon SNS**, **AWS EC2**, **AWS IAM**, and **CloudWatch**).

---

## 🏗 System Architecture

```mermaid
flowchart TD
    subgraph Users ["Users & Client Layer"]
        Admin["🛡 Admin"]
        Doctor["👨‍⚕️ Doctor"]
        Patient["👨‍👩‍👧‍👦 Patient"]
    end

    subgraph AppLayer ["Application Layer (AWS EC2)"]
        Nginx["Nginx Web Server (Reverse Proxy)"]
        Gunicorn["Gunicorn WSGI App Server"]
        Flask["Flask Web Application (Python 3)"]
    end

    subgraph AWSServices ["AWS Managed Services"]
        DynamoDB[("Amazon DynamoDB\n(Patients, Doctors, Appointments, Records)")]
        SNS["AWS SNS\n(SMS/Email Notifications)"]
        IAM["AWS IAM Role\n(Least Privilege EC2 Credentials)"]
        CloudWatch["AWS CloudWatch\n(Logs & Metrics Monitoring)"]
    end

    Admin -->|Audit, Manage Staff & Patients| Nginx
    Doctor -->|View Schedule, Log Diagnosis| Nginx
    Patient -->|Book Visits, View Rx History| Nginx

    Nginx -->|Proxy Requests| Gunicorn
    Gunicorn -->|Run WSGI| Flask

    Flask -->|CRUD Operations| DynamoDB
    Flask -->|Publish Alerts| SNS
    IAM -.->|Grants EC2 Role Access| DynamoDB
    IAM -.->|Grants EC2 Role Access| SNS
    Flask -->|Push System Logs| CloudWatch
    SNS -->|Email / SMS Alerts| Users
```

---

## 🛠 Tech Stack

- **Backend**: Python 3.10+, Flask 3.0, Werkzeug Password Hashing
- **Frontend**: Pure HTML5, Custom CSS3 (`static/css/style.css`), Jinja2 Templates (No React, Vue, Bootstrap, or Tailwind)
- **Database**: Amazon DynamoDB (boto3 SDK) with automatic local in-memory fallback for offline testing
- **Notifications**: Amazon SNS (Simple Notification Service)
- **Deployment**: AWS EC2 (Ubuntu 22.04 LTS), Gunicorn WSGI Server, Nginx Reverse Proxy
- **Security**: Role-Based Access Control (RBAC), Session Storage, AWS IAM Roles
- **Monitoring**: AWS CloudWatch Logs & EC2 Metrics

---

## 📁 Project Directory Structure

```text
AWS/
├── app.py                      # Flask application entry point
├── config.py                   # Configuration & environment loader
├── wsgi.py                     # Production Gunicorn WSGI launcher
├── requirements.txt            # Python package dependencies
├── .env.example                # Template environment variables
├── README.md                   # System documentation & deployment guide
├── TESTING.md                  # Detailed quality assurance test suite
│
├── services/
│   ├── dynamodb_service.py     # DynamoDB CRUD engine with local mock fallback
│   └── sns_service.py          # AWS SNS notification service with error handling
│
├── utils/
│   └── auth.py                 # RBAC decorators & session helpers
│
├── routes/
│   ├── auth.py                 # Authentication routes (Login, Register, Logout)
│   ├── admin.py                # Admin management routes
│   ├── patient.py              # Patient portal routes
│   └── doctor.py               # Doctor clinical portal routes
│
├── scripts/
│   └── init_dynamodb.py        # DynamoDB table creation & demo data seeding script
│
├── static/
│   └── css/
│       └── style.css           # Healthcare CSS stylesheet
│
└── templates/
    ├── base.html               # Master layout template
    ├── login.html              # Unified login page with role switcher
    ├── register.html           # Patient self-registration
    ├── admin/                  # Admin dashboard & management views
    ├── patient/                # Patient portal views
    └── doctor/                 # Doctor clinical portal views
```

---

## 🚀 Quick Local Setup & Development

### 1. Prerequisites
- Python 3.10+ installed
- `pip` package manager

### 2. Installation
```bash
# Clone or navigate to project directory
cd AWS

# Create and activate virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Default `.env` contents for local offline demonstration:
```ini
FLASK_SECRET_KEY=medtrack_secret_key_12345
FLASK_ENV=development
AWS_REGION=us-east-1
AWS_SNS_TOPIC_ARN=
```

### 4. Run Application
```bash
python app.py
```
Open `http://127.0.0.1:5000` in your web browser.

> [!NOTE]
> If AWS credentials/DynamoDB tables are not configured locally, MedTrack automatically runs in **Demo / Local Development Mode** with pre-populated test accounts:
> - **Admin**: `admin@medtrack.com` / `admin123`
> - **Doctor**: `sarah.jenkins@medtrack.com` / `doctor123`
> - **Patient**: `john.doe@example.com` / `patient123`

---

## 🗄 Amazon DynamoDB Setup

MedTrack uses 5 DynamoDB tables:

1. **`Patients`**: `patient_id` (Partition Key: String)
2. **`Doctors`**: `doctor_id` (Partition Key: String)
3. **`Appointments`**: `appointment_id` (Partition Key: String)
4. **`MedicalRecords`**: `record_id` (Partition Key: String)
5. **`Users`**: `email` (Partition Key: String)

### Programmatic Table Creation & Seeding
Once your AWS CLI credentials (`aws configure`) or environment variables are set:
```bash
python scripts/init_dynamodb.py
```
This script creates all tables in On-Demand billing mode (`PAY_PER_REQUEST`) and seeds default demo records into DynamoDB.

---

## 🔔 Amazon SNS Setup

1. Open the **AWS SNS Console** in your target region (e.g. `us-east-1`).
2. Click **Create Topic** -> Standard Topic -> Name: `MedTrackNotifications`.
3. Copy the generated **Topic ARN** (e.g. `arn:aws:sns:us-east-1:123456789012:MedTrackNotifications`).
4. Click **Create Subscription** -> Protocol: `Email` or `SMS` -> Endpoint: Your email address.
5. Confirm the subscription link sent to your email inbox.
6. Add the Topic ARN to your `.env` or EC2 environment variables:
   ```ini
   AWS_SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:MedTrackNotifications
   ```

---

## 🔐 AWS IAM Configuration

Create an IAM Role for your EC2 instance (e.g., `MedTrackEC2Role`) with least privilege permissions.

### IAM Policy JSON (`MedTrackPolicy.json`)
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DynamoDBAccess",
      "Effect": "Allow",
      "Action": [
        "dynamodb:GetItem",
        "dynamodb:PutItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:Scan",
        "dynamodb:Query",
        "dynamodb:ListTables"
      ],
      "Resource": "arn:aws:dynamodb:*:*:table/*"
    },
    {
      "Sid": "SNSAccess",
      "Effect": "Allow",
      "Action": [
        "sns:Publish"
      ],
      "Resource": "arn:aws:sns:*:*:MedTrackNotifications"
    },
    {
      "Sid": "CloudWatchLogs",
      "Effect": "Allow",
      "Action": [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ],
      "Resource": "*"
    }
  ]
}
```
Attach this policy to an IAM Role and assign the IAM Role to your EC2 instance. **Never place IAM secret keys inside application code.**

---

## 🌐 AWS EC2 Production Deployment Guide (Step-by-Step)

Follow these 15 sequential steps to deploy MedTrack on AWS EC2 with Gunicorn and Nginx:

### Step 1: Launch EC2 Instance
- In the AWS EC2 Console, click **Launch Instance**.
- **Name**: `MedTrack-Production-Server`
- **AMI**: Ubuntu Server 22.04 LTS (HVM), SSD Volume Type (Free tier eligible).
- **Instance Type**: `t2.micro` or `t3.micro`.
- **Key Pair**: Select your existing key pair or create a new `.pem` key pair (e.g. `medtrack-key.pem`).

### Step 2: Configure Security Group
In Network Settings, create or select a Security Group with these inbound rules:
- **SSH**: Port 22 (Source: My IP recommended for security)
- **HTTP**: Port 80 (Source: Anywhere `0.0.0.0/0`)
- **HTTPS**: Port 443 (Source: Anywhere `0.0.0.0/0`)

### Step 3: Connect to EC2 & Install Python
Connect to your EC2 instance via SSH:
```bash
ssh -i "medtrack-key.pem" ubuntu@<YOUR-EC2-PUBLIC-IP>
```
Update server packages and install Python 3, venv, and Nginx:
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-venv nginx git curl -y
```

### Step 4: Clone / Upload the Project
Create the application directory and transfer or clone the codebase:
```bash
sudo mkdir -p /var/www/medtrack
sudo chown -R ubuntu:ubuntu /var/www/medtrack
git clone <YOUR-GITHUB-REPO-URL> /var/www/medtrack
# (Or use scp/sftp to transfer files into /var/www/medtrack)
cd /var/www/medtrack
```

### Step 5: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 6: Install Requirements
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 7: Create & Attach IAM Role
1. In the **AWS IAM Console**, click **Roles** -> **Create Role**.
2. Select **AWS Service** -> **EC2**.
3. Attach the custom policy created using the JSON provided in the [AWS IAM Configuration](#-aws-iam-configuration) section above (or attach policies for DynamoDB, SNS, and CloudWatch).
4. Name the role: `MedTrackEC2Role` and click **Create Role**.
5. Return to the **EC2 Console**, select your instance -> **Actions** -> **Security** -> **Modify IAM Role**.
6. Select `MedTrackEC2Role` and click **Update IAM Role**.

### Step 8: Configure Environment Variables
Copy and configure the production `.env` file:
```bash
cp .env.example .env
nano .env
```
Ensure your configuration reflects production settings:
```ini
FLASK_SECRET_KEY=put_a_long_random_secret_key_here
FLASK_ENV=production
AWS_REGION=us-east-1
AWS_SNS_TOPIC_ARN=arn:aws:sns:us-east-1:123456789012:MedTrackNotifications
```
Save and exit (`Ctrl + O`, `Enter`, `Ctrl + X`).

### Step 9: Create DynamoDB Tables
Run the automated table creation and demo data seeding script:
```bash
python scripts/init_dynamodb.py
```
This automatically provisions all 5 DynamoDB tables (`Patients`, `Doctors`, `Appointments`, `MedicalRecords`, `Users`) in On-Demand (`PAY_PER_REQUEST`) mode and populates initial admin/staff accounts.

### Step 10: Configure Amazon SNS
1. In the **AWS SNS Console**, create a Standard Topic named `MedTrackNotifications`.
2. Click **Create Subscription** -> Protocol: `Email` -> Endpoint: your email.
3. Confirm the subscription link sent to your email inbox.
4. Paste the Topic ARN into `.env` (as configured in Step 8).

### Step 11: Run Gunicorn
Test Gunicorn manually to ensure the WSGI app launches cleanly:
```bash
gunicorn -c gunicorn.conf.py wsgi:app
```
Press `Ctrl + C` once verified.

### Step 12: Configure Nginx Reverse Proxy
Remove the default Nginx site configuration:
```bash
sudo rm -f /etc/nginx/sites-enabled/default
```
Create a new Nginx configuration for MedTrack:
```bash
sudo nano /etc/nginx/sites-available/medtrack
```
Paste the following server block:
```nginx
server {
    listen 80;
    server_name _;

    client_max_body_size 16M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /var/www/medtrack/static/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }
}
```
Enable the site and test Nginx configuration:
```bash
sudo ln -s /etc/nginx/sites-available/medtrack /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 13: Configure Systemd Service for Automatic Startup
Create a dedicated systemd service unit:
```bash
sudo nano /etc/systemd/system/medtrack.service
```
Paste the service configuration:
```ini
[Unit]
Description=MedTrack Gunicorn WSGI Application
After=network.target

[Service]
User=ubuntu
Group=www-data
WorkingDirectory=/var/www/medtrack
Environment="PATH=/var/www/medtrack/venv/bin"
ExecStart=/var/www/medtrack/venv/bin/gunicorn -c /var/www/medtrack/gunicorn.conf.py wsgi:app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Step 14: Start Application & Enable on Reboot
Reload systemd, start the MedTrack service, and enable it on system boot:
```bash
sudo systemctl daemon-reload
sudo systemctl start medtrack
sudo systemctl enable medtrack
sudo systemctl status medtrack
```

### Step 15: Test the Public Application
1. Open your web browser and navigate to `http://<YOUR-EC2-PUBLIC-IP>`.
2. Verify the health endpoint at `http://<YOUR-EC2-PUBLIC-IP>/health`.
3. Test logging in as:
   - **Admin**: `admin@medtrack.com` / `admin123`
   - **Doctor**: `sarah.jenkins@medtrack.com` / `doctor123`
   - **Patient**: `john.doe@example.com` / `patient123`

---

## 📊 AWS CloudWatch Monitoring & Logging

### 1. Monitoring EC2 CPU & Resource Usage
- In the **AWS CloudWatch Console**, navigate to **Metrics** -> **EC2** -> **Per-Instance Metrics**.
- Search for your instance ID and select `CPUUtilization`, `NetworkIn`, and `DiskReadBytes`.
- **Set a CloudWatch Alarm**:
  - Metric: `CPUUtilization` > 80% for 5 minutes.
  - Action: Send SNS notification to administrator email.

### 2. Monitoring Application Logs
- **Real-Time Service Logs (systemd)**:
  ```bash
  sudo journalctl -u medtrack -f
  ```
- **Nginx Access & Error Logs**:
  ```bash
  sudo tail -f /var/log/nginx/access.log
  sudo tail -f /var/log/nginx/error.log
  ```

### 3. CloudWatch Unified Agent Setup
To stream application and web server logs directly into CloudWatch Log Groups:
```bash
# Download and install the Amazon CloudWatch Agent on Ubuntu
wget https://s3.amazonaws.com/amazoncloudwatch-agent/ubuntu/amd64/latest/amazon-cloudwatch-agent.deb
sudo dpkg -i -E ./amazon-cloudwatch-agent.deb

# Start CloudWatch Agent using the provided configuration
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
    -a fetch-config \
    -m ec2 \
    -c file:/var/www/medtrack/scripts/amazon-cloudwatch-agent.json \
    -s
```
This automatically streams `/var/log/nginx/access.log` and `/var/log/nginx/error.log` into CloudWatch Log Groups `/medtrack/nginx/access` and `/medtrack/nginx/error`.

### 4. Application Health & Error Tracking
- Use the endpoint `GET /health` with CloudWatch Synthetics (or Route 53 Health Checks) to verify continuous application uptime.
- Errors logged by Flask or Gunicorn are highlighted with `[ERROR]` and `[WARNING]` tags for CloudWatch Metric Filters.

---

## 🛡 Security Considerations

- **Password Safety**: Passwords hashed using Werkzeug (`pbkdf2:sha256`).
- **Session Protection**: Flask sessions stored securely; direct URL bypass prevented via custom RBAC decorators.
- **IAM Authorization**: Zero hardcoded AWS access keys. Authentication is managed dynamically via EC2 IAM Instance Profiles.
- **Form Sanitization**: Input validation on registration, booking, and clinical records.

## 🎥 Project Demonstration Video

Watch the complete working demonstration of MedTrack – AWS Cloud-Enabled Healthcare Management System.

📺 Click Here to Watch the MedTrack Demo Video
https://drive.google.com/file/d/18xVwol8mj3jyb03ebQcKkRsNtcY5Aayc/view?usp=drive_link

The demonstration covers:

Project introduction and overview
Patient Dashboard
Doctor Dashboard
Admin Dashboard
Healthcare management functionalities
Technology stack and project architecture
