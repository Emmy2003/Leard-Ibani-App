import logging
import ssl
import smtplib
from email.message import EmailMessage

from .config import Settings

log = logging.getLogger("learn_ibani.mail")


class Mailer:
    def __init__(self, settings: Settings):
        self.s = settings

    def send(self, to: str, subject: str, body: str) -> None:
        if not self.s.smtp_host:
            if self.s.env == "production":
                raise RuntimeError("SMTP is not configured.")

            print(
                f"\n[DEV EMAIL] to={to}\n"
                f"  subject={subject}\n"
                f"  {body}\n",
                flush=True,
            )
            return

        message = EmailMessage()
        message["From"] = self.s.mail_from
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)

        if self.s.smtp_port == 465:
            smtp_client = smtplib.SMTP_SSL(
                self.s.smtp_host,
                self.s.smtp_port,
                timeout=15,
                context=ssl.create_default_context(),
            )
        else:
            smtp_client = smtplib.SMTP(
                self.s.smtp_host,
                self.s.smtp_port,
                timeout=15,
            )

        with smtp_client as smtp:
            if self.s.smtp_port != 465:
                smtp.starttls()
            if self.s.smtp_user:
                smtp.login(self.s.smtp_user, self.s.smtp_password)

            smtp.send_message(message)
