import logging
import smtplib
from email.message import EmailMessage

from .config import Settings

log = logging.getLogger("learn_ibani.mail")


class Mailer:
    """Sends email over SMTP. With no SMTP configured (development only) the message is printed to the
    server console. The code is NEVER returned to the browser."""

    def __init__(self, settings: Settings):
        self.s = settings

    def send(self, to: str, subject: str, body: str) -> None:
        if not self.s.smtp_host:
            if self.s.env == "production":
                raise RuntimeError("SMTP is not configured.")
            print(f"\n[DEV EMAIL] to={to}\n  subject={subject}\n  {body}\n", flush=True)
            return
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.s.mail_from, to, subject
        msg.set_content(body)
        with smtplib.SMTP(self.s.smtp_host, self.s.smtp_port, timeout=15) as smtp:
            smtp.starttls()
            if self.s.smtp_user:
                smtp.login(self.s.smtp_user, self.s.smtp_password)
            smtp.send_message(msg)
