import smtplib
from email.mime.text import MIMEText

def send_email(subject, message, to_email):
    from_email = "xrpbot600@gmail.com"
    password = "saeg sclb lgmi yggp"

    msg = MIMEText(message)
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(from_email, password)
            server.sendmail(from_email, to_email, msg.as_string())
        print("[EMAIL SENT]")
    except Exception as e:
        print(f"[EMAIL ERROR] {e}")
