import logging
from config import Config

logger = logging.getLogger(__name__)

def send_notification(subject, message):
    """
    Publish notification to AWS SNS Topic.
    Returns (success: bool, status_message: str)
    """
    topic_arn = Config.AWS_SNS_TOPIC_ARN

    if not topic_arn:
        log_msg = f"[MOCK SNS] Notification logged locally (SNS Topic ARN not configured):\nSubject: {subject}\nMessage: {message}"
        logger.info(log_msg)
        return False, "SNS Topic ARN not configured. Notification simulated locally."

    try:
        import boto3
        kwargs = {"region_name": Config.AWS_REGION}
        if Config.AWS_ACCESS_KEY_ID and Config.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_access_key_id"] = Config.AWS_ACCESS_KEY_ID
            kwargs["aws_secret_access_key"] = Config.AWS_SECRET_ACCESS_KEY

        sns_client = boto3.client('sns', **kwargs)
        response = sns_client.publish(
            TopicArn=topic_arn,
            Subject=subject[:100],  # SNS subject limit is 100 chars
            Message=message
        )
        msg_id = response.get('MessageId', 'N/A')
        logger.info(f"SNS notification sent successfully. MessageID: {msg_id}")
        return True, f"Notification sent via AWS SNS (Message ID: {msg_id})"
    except Exception as e:
        logger.warning(f"Failed to send AWS SNS notification ({str(e)}). Simulating notification.")
        return False, f"SNS Notification Error: {str(e)}"

def notify_appointment_booked(patient_name, doctor_name, appt_date, appt_time):
    subject = "MedTrack: New Appointment Booked"
    message = (
        f"Hello {patient_name},\n\n"
        f"Your appointment request with {doctor_name} on {appt_date} at {appt_time} has been received.\n"
        f"Status: Pending Confirmation.\n\n"
        f"Thank you for choosing MedTrack Healthcare System."
    )
    return send_notification(subject, message)

def notify_appointment_status_change(patient_name, doctor_name, appt_date, new_status):
    subject = f"MedTrack: Appointment {new_status}"
    message = (
        f"Hello {patient_name},\n\n"
        f"Your appointment with {doctor_name} scheduled for {appt_date} has been updated to: {new_status}.\n\n"
        f"Log in to your MedTrack patient dashboard for complete details."
    )
    return send_notification(subject, message)

def notify_medical_record_created(patient_name, doctor_name, diagnosis):
    subject = "MedTrack: New Medical Diagnosis & Prescription Added"
    message = (
        f"Hello {patient_name},\n\n"
        f"{doctor_name} has updated your medical records with diagnosis: '{diagnosis}'.\n\n"
        f"Please log in to your MedTrack patient portal to review your prescription and care notes."
    )
    return send_notification(subject, message)
