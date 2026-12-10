import logging
import ssl
import smtplib
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from email.message import EmailMessage

from .config import Settings

log = logging.getLogger("learn_ibani.mail")


class MailError(RuntimeError):
    pass


class Mailer:
    def __init__(self, settings: Settings):
        self.s = settings

    def send(self, to: str, subject: str, body: str) -> None:
        if self.s.brevo_api_key:
            self._send_brevo(to, subject, body)
            return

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

    def _send_brevo(self, to: str, subject: str, body: str) -> None:
        sender_name = self.s.brevo_sender_name or "Learn Ibani"
        sender_email = self._sender_email()
        payload = json.dumps({
            "sender": {"name": sender_name, "email": sender_email},
            "to": [{"email": to}],
            "subject": subject,
            "textContent": body,
        }).encode("utf-8")
        request = Request(
            "https://api.brevo.com/v3/smtp/email",
            data=payload,
            method="POST",
            headers={
                "accept": "application/json",
                "api-key": self.s.brevo_api_key,
                "content-type": "application/json",
            },
        )

        try:
            with urlopen(request, timeout=20) as response:
                if response.status >= 400:
                    raise MailError("Brevo rejected the email request.")
        except HTTPError as error:
            detail = error.read().decode("utf-8", "replace")
            log.error("Brevo rejected email: HTTP %s %s", error.code, detail)
            raise MailError("The email provider rejected the request.") from error
        except URLError as error:
            log.error("Brevo request failed: %s", error.reason)
            raise MailError("Could not reach the email provider.") from error

    def _sender_email(self) -> str:
        raw = self.s.mail_from.strip()
        if "<" in raw and raw.endswith(">"):
            return raw.rsplit("<", 1)[1].rstrip(">").strip()
        return raw
