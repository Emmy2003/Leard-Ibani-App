import unittest
from unittest.mock import ANY, patch
import json

from app.config import Settings
from app.mailer import Mailer


class MailerTests(unittest.TestCase):
    def test_brevo_api_is_used_before_smtp(self):
        settings = Settings(
            secret_key="k" * 32,
            brevo_api_key="test-key",
            mail_from="Learn Ibani <sender@example.com>",
            smtp_host="smtp.example.com",
        )
        response = unittest.mock.MagicMock()
        response.status = 201
        response.__enter__.return_value = response

        with patch("app.mailer.urlopen", return_value=response) as urlopen:
            Mailer(settings).send("learner@example.com", "Subject", "Body")

        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("Api-key"), "test-key")
        payload = json.loads(request.data.decode("utf-8"))
        self.assertEqual(payload["sender"]["email"], "sender@example.com")
        self.assertEqual(payload["to"][0]["email"], "learner@example.com")

    def test_port_465_uses_implicit_tls(self):
        settings = Settings(
            secret_key="k" * 32,
            smtp_host="smtp.example.com",
            smtp_port=465,
            smtp_user="mailer",
            smtp_password="password",
        )

        with patch("app.mailer.smtplib.SMTP_SSL") as smtp_ssl:
            smtp = smtp_ssl.return_value.__enter__.return_value
            Mailer(settings).send("learner@example.com", "Subject", "Body")

        smtp_ssl.assert_called_once_with(
            "smtp.example.com",
            465,
            timeout=15,
            context=ANY,
        )
        smtp.starttls.assert_not_called()
        smtp.login.assert_called_once_with("mailer", "password")
        smtp.send_message.assert_called_once()

    def test_port_587_uses_starttls(self):
        settings = Settings(
            secret_key="k" * 32,
            smtp_host="smtp.example.com",
            smtp_port=587,
        )

        with patch("app.mailer.smtplib.SMTP") as smtp_constructor:
            smtp = smtp_constructor.return_value.__enter__.return_value
            Mailer(settings).send("learner@example.com", "Subject", "Body")

        smtp_constructor.assert_called_once_with(
            "smtp.example.com",
            587,
            timeout=15,
        )
        smtp.starttls.assert_called_once_with()
        smtp.send_message.assert_called_once()
