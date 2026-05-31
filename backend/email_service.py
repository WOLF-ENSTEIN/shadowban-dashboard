import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv

load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "info@shioritamano.com")
SMTP_PASS = os.getenv("SMTP_PASS", "")
NOTIFY_EMAIL = os.getenv("NOTIFY_EMAIL", "info@shioritamano.com")


def send_notification(subject: str, body: str, to: str = None) -> bool:
    to = to or NOTIFY_EMAIL
    if not SMTP_PASS:
        print(f"[EMAIL MOCK] To: {to} | Subject: {subject}")
        print(f"[EMAIL MOCK] Body:\n{body}")
        return True

    msg = MIMEMultipart()
    msg["From"] = f"Shiori Tamano Security <{SMTP_USER}>"
    msg["To"] = to
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")
        return False


def notify_new_ban(competitor_name: str, reason: str, tier: str):
    subject = f"[SHADOWBAN] New adversary flagged - {competitor_name}"
    body = f"""
    <h2>Shadowban Alert</h2>
    <p><strong>Competitor:</strong> {competitor_name}</p>
    <p><strong>Tier:</strong> {tier}</p>
    <p><strong>Reason:</strong> {reason}</p>
    <p><strong>Time:</strong> {func.now()}</p>
    """
    return send_notification(subject, body)


def notify_access_attempt(competitor_name: str, ip: str, details: str = ""):
    subject = f"[SHADOWBAN ATTEMPT] {competitor_name} tried to access"
    body = f"""
    <h2>Access Attempt Blocked</h2>
    <p><strong>Competitor:</strong> {competitor_name}</p>
    <p><strong>IP Address:</strong> {ip}</p>
    <p><strong>Details:</strong> {details}</p>
    <p><strong>Time:</strong> {func.now()}</p>
    """
    return send_notification(subject, body)


def notify_ota_intercept(competitor_name: str, ota_source: str, details: str = ""):
    subject = f"[OTA BLOCK] {competitor_name} via {ota_source}"
    body = f"""
    <h2>OTA Intercept</h2>
    <p><strong>Competitor:</strong> {competitor_name}</p>
    <p><strong>OTA Source:</strong> {ota_source}</p>
    <p><strong>Details:</strong> {details}</p>
    <p><strong>Time:</strong> {func.now()}</p>
    """
    return send_notification(subject, body)
