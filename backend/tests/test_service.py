from app.service import ApiError, Service
from app.config import Settings
from app import db, oauth, security
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


PW = "Ibani2026!"
WRONG = "Wrong1234!"
NEW_PW = "Newpass2026!"
REPORT_TEXT = "The word for river is spelled wrongly"


class FakeMail:
    def __init__(self):
        self.sent = []

    def send(self, to, subject, body):
        self.sent.append((to, subject, body))

    def last_code(self):
        return self.sent[-1][1].split(": ")[1]


class Clock:
    def __init__(self):
        self.t = 1_800_000_000

    def __call__(self):
        return self.t


def make(**kw):
    settings = Settings(secret_key="k" * 32, fail_delay=0, **kw)
    clock, mail = Clock(), FakeMail()
    service = Service(db.connect("sqlite:///:memory:"),
                      settings, mail, clock=clock, sleep=lambda x: None)
    return service, clock, mail


def err(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except ApiError as e:
        return e
    raise AssertionError("expected ApiError")


def count(svc, table):
    return svc.db.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"]


class ServiceTestCase(unittest.TestCase):
    def setUp(self):
        self.svc, self.clock, self.mail = make()
        self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")

    def row(self):
        return self.svc._user("emma@x.com")

    def send(self, purpose="verify", email="emma@x.com", ip="1.1.1.1"):
        return self.svc.send_otp(email, purpose, "email", ip)

    def bad_logins(self, times, ip, email="emma@x.com"):
        for _ in range(times):
            err(self.svc.login, email, WRONG, ip)


class AccountTests(ServiceTestCase):
    def test_change_password(self):
        row = self.row()
        old_token = security.make_token(
            self.svc.s.secret_key, row["id"], row["token_version"], self.clock(), 3600)
        self.assertIsNotNone(self.svc.user_from_token(old_token))

        self.assertEqual(err(self.svc.change_password, row,
                         WRONG, NEW_PW).code, "wrong_password")
        self.assertEqual(err(self.svc.change_password, row,
                         PW, "short").code, "weak_password")
        self.assertEqual(err(self.svc.change_password, row,
                         PW, PW).code, "same_password")

        session = self.svc.change_password(row, PW, NEW_PW)
        self.assertIsNone(self.svc.user_from_token(old_token))
        self.assertIsNotNone(self.svc.user_from_token(session["token"]))

        self.svc.login("emma@x.com", NEW_PW, "1.1.1.1")
        self.assertEqual(err(self.svc.login, "emma@x.com",
                         PW, "1.1.1.1").status, 401)

    def test_change_password_is_rate_limited(self):
        row = self.row()
        for _ in range(5):
            self.assertEqual(err(self.svc.change_password, row,
                             WRONG, NEW_PW).code, "wrong_password")
        self.assertEqual(err(self.svc.change_password, row,
                         PW, NEW_PW).code, "rate_limited")

    def test_delete_account(self):
        row = self.row()
        self.assertEqual(err(self.svc.delete_account, row,
                         WRONG).code, "wrong_password")
        self.assertIsNotNone(self.row())

        self.svc.delete_account(row, PW)
        self.assertIsNone(self.row())
        self.assertEqual(err(self.svc.login, "emma@x.com",
                         PW, "1.1.1.1").status, 401)

    def test_export_data(self):
        row = self.row()
        self.svc.add_report(row, "/lesson/1", REPORT_TEXT)
        data = self.svc.export_data(row)
        self.assertEqual(data["account"]["email"], "emma@x.com")
        self.assertEqual(len(data["reports"]), 1)
        self.assertNotIn("pw", str(data["account"]))

    def test_reports(self):
        row = self.row()
        self.assertEqual(err(self.svc.add_report, row,
                         "/lesson/1", "x").code, "invalid_message")
        for _ in range(10):
            self.svc.add_report(row, "/lesson/1", REPORT_TEXT)
        self.assertEqual(err(self.svc.add_report, row, "/lesson/1",
                         "Another mistake here").code, "rate_limited")

        self.svc.delete_account(row, PW)
        self.assertEqual(count(self.svc, "reports"), 0)

    def test_profile_update_is_validated(self):
        row = self.row()
        self.assertEqual(err(self.svc.update_profile, row, {
                         "preferredName": "<script>"}).code, "invalid_preferred_name")
        self.assertEqual(err(self.svc.update_profile, row, {
                         "country": "<b>NG</b>"}).code, "invalid_country")

        user = self.svc.update_profile(
            row, {"preferredName": "Emmy", "country": "Nigeria",
                  "evil": "x", "dailyMinutes": 10}
        )
        self.assertEqual(
            (user["preferredName"], user["country"]), ("Emmy", "Nigeria"))
        self.assertNotIn("evil", user)

    def test_tampered_token_is_rejected(self):
        token = self.svc.login("emma@x.com", PW, "1.1.1.1")["token"]
        self.assertIsNone(self.svc.user_from_token(token[:-3] + "abc"))
        self.assertIsNone(self.svc.user_from_token("not.a.token"))


class SignupAndLoginTests(ServiceTestCase):
    def test_signup_validation(self):
        cases = [
            ("E", "a@b.com", PW, "invalid_name"),
            ("<b>x</b>", "a@b.com", PW, "invalid_name"),
            ("Okay Name", "bad", PW, "invalid_email"),
            ("Okay Name", '"><img>@a.com', PW, "invalid_email"),
            ("Okay Name", "a@b.com", "abc", "weak_password"),
            ("Okay Name", "a@b.com", "abcdefgh1!", "weak_password"),
            ("Okay Name", "a@b.com", "A" * 200 + "a1!", "weak_password"),
        ]
        for name, email, password, code in cases:
            self.assertEqual(err(self.svc.signup, name, email,
                             password, "9.9.9.9").code, code)

    def test_duplicate_email(self):
        self.assertEqual(err(self.svc.signup, "Emma Test",
                         "EMMA@x.com", PW, "2.2.2.2").code, "exists")

    def test_sql_text_is_harmless(self):
        self.assertEqual(err(self.svc.login, "' OR 1=1 --@x.com",
                         PW, "3.3.3.3").code, "invalid_email")
        self.assertEqual(err(self.svc.login, "emma@x.com' OR '1'='1",
                         PW, "3.3.3.3").code, "invalid_email")
        self.assertEqual(err(self.svc.login, "emma@x.com",
                         "' OR '1'='1' --", "3.3.3.3").code, "wrong_credentials")
        self.assertEqual(count(self.svc, "users"), 1)

    def test_password_is_hashed(self):
        stored = self.svc.db.execute("SELECT pw FROM users").fetchone()["pw"]
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn(PW, stored)

    def test_lockout_after_four_wrong_passwords(self):
        for left in (3, 2, 1):
            e = err(self.svc.login, "emma@x.com", WRONG, "4.4.4.4")
            self.assertEqual((e.code, e.attempts_left),
                             ("wrong_credentials", left))

        e = err(self.svc.login, "emma@x.com", WRONG, "4.4.4.4")
        self.assertEqual((e.status, e.code, e.retry_after),
                         (423, "locked", 3600))
        self.assertEqual(err(self.svc.login, "emma@x.com",
                         PW, "4.4.4.4").code, "locked")

        self.clock.t += 3601
        self.assertTrue(self.svc.login("emma@x.com", PW, "4.4.4.4")["token"])

    def test_second_lock_lasts_two_hours(self):
        self.bad_logins(4, "5.5.5.5")
        self.clock.t += 3601
        self.bad_logins(3, "5.5.5.5")
        e = err(self.svc.login, "emma@x.com", WRONG, "5.5.5.5")
        self.assertEqual(e.retry_after, 7200)

    def test_unknown_email_looks_the_same(self):
        e = err(self.svc.login, "ghost@x.com", WRONG, "6.6.6.6")
        self.assertEqual((e.code, e.attempts_left), ("wrong_credentials", 3))
        for _ in range(3):
            e = err(self.svc.login, "ghost@x.com", WRONG, "6.6.6.6")
        self.assertEqual(e.code, "locked")

    def test_ip_limit_stops_password_spraying(self):
        for i in range(20):
            err(self.svc.login, f"user{i}@x.com", WRONG, "7.7.7.7")
        e = err(self.svc.login, "another@x.com", WRONG, "7.7.7.7")
        self.assertEqual((e.status, e.code), (429, "rate_limited"))
        self.assertGreater(e.retry_after, 0)


class OtpTests(ServiceTestCase):
    def test_code_works_once_and_is_stored_hashed(self):
        self.assertTrue(self.send()["sent"])
        code = self.mail.last_code()
        stored = self.svc.db.execute(
            "SELECT code_hash FROM otps").fetchone()["code_hash"]
        self.assertNotIn(code, stored)

        result = self.svc.verify_otp("emma@x.com", code)
        self.assertTrue(result["user"]["verified"])
        self.assertEqual(
            err(self.svc.verify_otp, "emma@x.com", code).code, "invalid_code")

    def test_wrong_tries_block_even_the_right_code(self):
        self.send()
        code = self.mail.last_code()
        wrong = "000000" if code != "000000" else "111111"
        for left in (4, 3, 2, 1, 0):
            self.assertEqual(
                err(self.svc.verify_otp, "emma@x.com", wrong).attempts_left, left)
        self.assertEqual(
            err(self.svc.verify_otp, "emma@x.com", code).code, "invalid_code")

    def test_expiry_cooldown_and_hourly_cap(self):
        self.send()
        self.assertEqual(err(self.send).code, "wait")

        code = self.mail.last_code()
        self.clock.t += 301
        self.assertEqual(
            err(self.svc.verify_otp, "emma@x.com", code).code, "invalid_code")

        for _ in range(4):
            self.clock.t += 31
            self.send()
        self.clock.t += 31
        self.assertEqual(err(self.send).code, "rate_limited")

    def test_new_code_replaces_old_code(self):
        self.send()
        old = self.mail.last_code()
        self.clock.t += 31
        self.send()
        new = self.mail.last_code()
        if old != new:
            self.assertEqual(
                err(self.svc.verify_otp, "emma@x.com", old).code, "invalid_code")
        self.assertTrue(self.svc.verify_otp("emma@x.com", new)["token"])

    def test_sms_is_not_faked(self):
        self.assertEqual(err(self.svc.send_otp, "emma@x.com",
                         "verify", "sms", "1.1.1.1").status, 501)


class ResetPasswordTests(ServiceTestCase):
    def test_unknown_email_gets_same_answer_and_no_mail(self):
        self.assertTrue(self.send("reset", email="ghost@x.com")["sent"])
        self.assertEqual(len(self.mail.sent), 0)

    def test_reset_clears_lock_and_old_sessions(self):
        token = self.svc.login("emma@x.com", PW, "1.1.1.1")["token"]
        self.bad_logins(4, "8.8.8.8")

        self.send("reset", ip="8.8.8.8")
        code = self.mail.last_code()
        self.assertEqual(err(self.svc.reset_password,
                         "emma@x.com", code, "weak").code, "weak_password")
        self.svc.reset_password("emma@x.com", code, NEW_PW)

        self.assertIsNone(self.svc.user_from_token(token))
        self.assertTrue(self.svc.login(
            "emma@x.com", NEW_PW, "8.8.8.8")["token"])
        self.assertEqual(err(self.svc.login, "emma@x.com", PW,
                         "8.8.8.8").code, "wrong_credentials")

    def test_verify_code_cannot_reset_a_password(self):
        self.send("verify")
        code = self.mail.last_code()
        self.assertEqual(err(self.svc.reset_password,
                         "emma@x.com", code, NEW_PW).code, "invalid_code")


class DatabaseTests(unittest.TestCase):
    def test_queries_are_postgres_safe(self):
        path = os.path.join(os.path.dirname(__file__),
                            "..", "app", "service.py")
        with open(path) as f:
            queries = re.findall(r'execute\(\s*"([^"]+)"', f.read())

        self.assertGreater(len(queries), 15)
        for query in queries:
            self.assertNotIn("%", query)
            self.assertNotIn("INSERT OR", query.upper())
            self.assertNotIn("AUTOINCREMENT", query.upper())
            self.assertIsNone(re.search(r"\bat\b", query))

        self.assertIn("BIGSERIAL PRIMARY KEY", db.POSTGRES_SCHEMA)
        self.assertNotIn("AUTOINCREMENT", db.POSTGRES_SCHEMA)

    def test_refusal_is_saved_but_crash_is_rolled_back(self):
        svc, _, _ = make()
        svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")

        err(svc.login, "emma@x.com", WRONG, "1.1.1.1")
        self.assertEqual(svc.db.execute(
            "SELECT fails FROM lockouts").fetchone()["fails"], 1)

        with self.assertRaises(RuntimeError):
            with svc._tx():
                svc.db.execute("DELETE FROM users")
                raise RuntimeError("crash")
        self.assertEqual(count(svc, "users"), 1)


class SocialTests(unittest.TestCase):
    def setUp(self):
        self.svc, self.clock, self.mail = make()

    def signup_verified_emma(self):
        self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        self.svc.verify_otp("emma@x.com", self.mail.last_code())

    def test_new_google_user_is_created_and_verified(self):
        first = self.svc.oauth_login(
            "google", "g1", "New.Person@Gmail.com", True, "New Person")
        user = first["user"]
        self.assertEqual((user["email"], user["verified"], user["name"]),
                         ("new.person@gmail.com", True, "New Person"))

        again = self.svc.oauth_login(
            "google", "g1", "changed@gmail.com", True, "x")
        self.assertEqual(again["user"]["id"], user["id"])

    def test_social_account_has_no_usable_password(self):
        self.svc.oauth_login("google", "g1", "p@x.com", True, "Pat")
        self.assertEqual(err(self.svc.login, "p@x.com",
                         "Anything123!", "1.1.1.1").code, "wrong_credentials")

    def test_verified_email_links_to_existing_account(self):
        self.signup_verified_emma()
        a = self.svc.login("emma@x.com", PW, "1.1.1.1")
        b = self.svc.oauth_login("linkedin", "li9", "emma@x.com", True, "Emma")
        self.assertEqual(a["user"]["id"], b["user"]["id"])
        self.assertTrue(self.svc.login("emma@x.com", PW, "1.1.1.1")["token"])

    def test_attacker_password_dies_when_real_owner_signs_in(self):
        self.svc.signup("Attacker", "victim@x.com", PW, "6.6.6.6")
        result = self.svc.oauth_login(
            "google", "victim-google", "victim@x.com", True, "Victim")
        self.assertTrue(result["user"]["verified"])
        self.assertEqual(err(self.svc.login, "victim@x.com",
                         PW, "6.6.6.6").code, "wrong_credentials")

    def test_unverified_provider_email_never_links(self):
        self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        e = err(self.svc.oauth_login, "facebook",
                "fb1", "emma@x.com", False, "Emma")
        self.assertEqual(e.code, "exists")

    def test_unverified_facebook_user_must_still_verify(self):
        result = self.svc.oauth_login(
            "facebook", "fb2", "fbuser@x.com", False, "Fb User")
        self.assertFalse(result["user"]["verified"])

    def test_missing_email_and_unsafe_names(self):
        self.assertEqual(err(self.svc.oauth_login, "facebook",
                         "fb3", "", False, "No Email").code, "no_email")

        result = self.svc.oauth_login(
            "google", "g7", "cool.kid@x.com", True, "<script>alert(1)</script> 123")
        name = result["user"]["name"]
        self.assertNotIn("<", name)
        self.assertGreaterEqual(len(name), 2)

    def test_login_code_is_single_use_and_expires(self):
        uid = self.svc.oauth_login(
            "google", "g1", "p@x.com", True, "Pat")["user"]["id"]

        code = self.svc.issue_login_code(uid)
        self.assertTrue(self.svc.exchange_login_code(code)["token"])
        self.assertEqual(err(self.svc.exchange_login_code,
                         code).code, "invalid_code")

        late_code = self.svc.issue_login_code(uid)
        self.clock.t += 61
        self.assertEqual(err(self.svc.exchange_login_code,
                         late_code).code, "invalid_code")
        self.assertEqual(err(self.svc.exchange_login_code,
                         "made-up").code, "invalid_code")

    def test_state_and_urls(self):
        settings = Settings(
            secret_key="k" * 32,
            google_client_id="id",
            google_client_secret="sec",
            public_api_url="https://api.example.com",
        )
        self.assertEqual(oauth.enabled(settings), {
                         "google": True, "facebook": False, "linkedin": False})

        state = oauth.make_state(settings, "google", "nonce1", 1_800_000_000)
        self.assertFalse(oauth.read_state(
            settings, state, "google", "other-nonce"))
        self.assertFalse(oauth.read_state(
            settings, state, "facebook", "nonce1"))
        self.assertFalse(oauth.read_state(
            settings, state + "x", "google", "nonce1"))
        self.assertFalse(oauth.read_state(settings, state, "google", ""))

        url = oauth.authorize_url(settings, "google", state)
        self.assertIn(
            "redirect_uri=https%3A%2F%2Fapi.example.com%2Fapi%2Fauth%2Foauth%2Fgoogle%2Fcallback", url)
        self.assertIn("client_id=id", url)


if __name__ == "__main__":
    unittest.main(verbosity=2)
