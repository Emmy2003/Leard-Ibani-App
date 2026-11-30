import os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import db, security
from app import oauth
from app.config import Settings
from app.service import ApiError, Service


class FakeMail:
    def __init__(self): self.sent = []
    def send(self, to, subject, body): self.sent.append((to, subject, body))
    def last_code(self): return self.sent[-1][1].split(": ")[1]


class Clock:
    def __init__(self): self.t = 1_800_000_000
    def __call__(self): return self.t


def make(**kw):
    s = Settings(secret_key="k" * 32, fail_delay=0, **kw)
    clock, mail = Clock(), FakeMail()
    return Service(db.connect("sqlite:///:memory:"), s, mail, clock=clock, sleep=lambda x: None), clock, mail


def err(fn, *a, **k):
    try:
        fn(*a, **k)
    except ApiError as e:
        return e
    raise AssertionError("expected ApiError")


PW = "Ibani2026!"


class Tests(unittest.TestCase):
    def setUp(self):
        self.svc, self.clock, self.mail = make()
        self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")

    def test_change_password(self):
        row = self.svc._user("emma@x.com")
        old_token = security.make_token(self.svc.s.secret_key, row["id"], row["token_version"], self.clock(), 3600)
        self.assertIsNotNone(self.svc.user_from_token(old_token))
        self.assertEqual(err(self.svc.change_password, row, "Wrong1234!", "Newpass2026!").code, "wrong_password")
        self.assertEqual(err(self.svc.change_password, row, PW, "short").code, "weak_password")
        self.assertEqual(err(self.svc.change_password, row, PW, PW).code, "same_password")
        s = self.svc.change_password(row, PW, "Newpass2026!")
        self.assertTrue(s["token"])
        self.assertIsNone(self.svc.user_from_token(old_token))              # other devices are signed out
        self.assertIsNotNone(self.svc.user_from_token(s["token"]))          # this one stays in
        self.svc.login("emma@x.com", "Newpass2026!", "1.1.1.1")
        self.assertEqual(err(self.svc.login, "emma@x.com", PW, "1.1.1.1").status, 401)

    def test_change_password_is_rate_limited(self):
        row = self.svc._user("emma@x.com")
        for _ in range(5):
            self.assertEqual(err(self.svc.change_password, row, "Wrong1234!", "Newpass2026!").code, "wrong_password")
        self.assertEqual(err(self.svc.change_password, row, PW, "Newpass2026!").code, "rate_limited")

    def test_delete_account(self):
        row = self.svc._user("emma@x.com")
        self.assertEqual(err(self.svc.delete_account, row, "Wrong1234!").code, "wrong_password")
        self.assertIsNotNone(self.svc._user("emma@x.com"))
        self.svc.delete_account(row, PW)
        self.assertIsNone(self.svc._user("emma@x.com"))
        self.assertEqual(err(self.svc.login, "emma@x.com", PW, "1.1.1.1").status, 401)

    def test_export_data(self):
        row = self.svc._user("emma@x.com")
        self.svc.add_report(row, "/lesson/1", "The word for river is spelled wrongly")
        d = self.svc.export_data(row)
        self.assertEqual(d["account"]["email"], "emma@x.com")
        self.assertEqual(len(d["reports"]), 1)
        self.assertNotIn("pw", str(d["account"]))

    def test_reports(self):
        row = self.svc._user("emma@x.com")
        self.assertEqual(err(self.svc.add_report, row, "/lesson/1", "x").code, "invalid_message")
        for _ in range(10):
            self.svc.add_report(row, "/lesson/1", "The word for river is spelled wrongly")
        self.assertEqual(err(self.svc.add_report, row, "/lesson/1", "Another mistake here").code, "rate_limited")
        self.svc.delete_account(row, PW)
        self.assertEqual(self.svc.db.execute("SELECT COUNT(*) AS n FROM reports").fetchone()["n"], 0)

    # --- validation
    def test_validation(self):
        for name, email, pw, code in [("E", "a@b.com", PW, "invalid_name"), ("<b>x</b>", "a@b.com", PW, "invalid_name"), ("Okay Name", "bad", PW, "invalid_email"),
                                      ("Okay Name", '"><img>@a.com', PW, "invalid_email"), ("Okay Name", "a@b.com", "abc", "weak_password"),
                                      ("Okay Name", "a@b.com", "abcdefgh1!", "weak_password"), ("Okay Name", "a@b.com", "A" * 200 + "a1!", "weak_password")]:
            self.assertEqual(err(self.svc.signup, name, email, pw, "9.9.9.9").code, code, (name, email, pw))

    def test_duplicate_and_sql_text(self):
        self.assertEqual(err(self.svc.signup, "Emma Test", "EMMA@x.com", PW, "2.2.2.2").code, "exists")
        e = err(self.svc.login, "' OR 1=1 --@x.com", PW, "3.3.3.3")
        self.assertEqual(e.code, "invalid_email")  # quotes are refused outright
        e = err(self.svc.login, "emma@x.com' OR '1'='1", PW, "3.3.3.3")
        self.assertEqual(e.code, "invalid_email")
        # even a SQL string inside the PASSWORD is only ever treated as a password
        e = err(self.svc.login, "emma@x.com", "' OR '1'='1' --", "3.3.3.3")
        self.assertEqual(e.code, "wrong_credentials")
        self.assertEqual(self.svc.db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"], 1)

    # --- password storage
    def test_password_is_hashed(self):
        stored = self.svc.db.execute("SELECT pw FROM users").fetchone()["pw"]
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn(PW, stored)

    # --- lockout
    def test_lockout_after_4(self):
        for i in (3, 2, 1):
            e = err(self.svc.login, "emma@x.com", "Wrong1234!", "4.4.4.4")
            self.assertEqual((e.code, e.attempts_left), ("wrong_credentials", i))
        e = err(self.svc.login, "emma@x.com", "Wrong1234!", "4.4.4.4")
        self.assertEqual((e.status, e.code, e.retry_after), (423, "locked", 3600))
        self.assertEqual(err(self.svc.login, "emma@x.com", PW, "4.4.4.4").code, "locked")  # correct password still refused
        self.clock.t += 3601
        self.assertTrue(self.svc.login("emma@x.com", PW, "4.4.4.4")["token"])  # works after the hour

    def test_second_lock_is_two_hours(self):
        for _ in range(4): err(self.svc.login, "emma@x.com", "Wrong1234!", "5.5.5.5")
        self.clock.t += 3601
        for _ in range(3): err(self.svc.login, "emma@x.com", "Wrong1234!", "5.5.5.5")
        e = err(self.svc.login, "emma@x.com", "Wrong1234!", "5.5.5.5")
        self.assertEqual(e.retry_after, 7200)

    def test_unknown_email_looks_the_same(self):
        e = err(self.svc.login, "ghost@x.com", "Wrong1234!", "6.6.6.6")
        self.assertEqual((e.code, e.attempts_left), ("wrong_credentials", 3))
        for _ in range(3): e = err(self.svc.login, "ghost@x.com", "Wrong1234!", "6.6.6.6")
        self.assertEqual(e.code, "locked")

    def test_ip_limit_stops_password_spraying(self):
        for i in range(20):
            err(self.svc.login, f"user{i}@x.com", "Wrong1234!", "7.7.7.7")
        e = err(self.svc.login, "another@x.com", "Wrong1234!", "7.7.7.7")
        self.assertEqual((e.status, e.code), (429, "rate_limited"))
        self.assertTrue(e.retry_after > 0)

    # --- OTP
    def test_otp_flow_and_hashing(self):
        r = self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        self.assertTrue(r["sent"])
        code = self.mail.last_code()
        stored = self.svc.db.execute("SELECT code_hash FROM otps").fetchone()["code_hash"]
        self.assertNotIn(code, stored)
        res = self.svc.verify_otp("emma@x.com", code)
        self.assertTrue(res["user"]["verified"])
        self.assertEqual(err(self.svc.verify_otp, "emma@x.com", code).code, "invalid_code")  # one use only

    def test_otp_wrong_tries_then_blocked_even_with_right_code(self):
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        code = self.mail.last_code()
        wrong = "000000" if code != "000000" else "111111"
        for left in (4, 3, 2, 1, 0):
            self.assertEqual(err(self.svc.verify_otp, "emma@x.com", wrong).attempts_left, left)
        self.assertEqual(err(self.svc.verify_otp, "emma@x.com", code).code, "invalid_code")

    def test_otp_expiry_cooldown_and_hourly_cap(self):
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        self.assertEqual(err(self.svc.send_otp, "emma@x.com", "verify", "email", "1.1.1.1").code, "wait")
        code = self.mail.last_code()
        self.clock.t += 301
        self.assertEqual(err(self.svc.verify_otp, "emma@x.com", code).code, "invalid_code")  # expired
        for _ in range(4):
            self.clock.t += 31
            self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        self.clock.t += 31
        self.assertEqual(err(self.svc.send_otp, "emma@x.com", "verify", "email", "1.1.1.1").code, "rate_limited")  # 6th in an hour

    def test_new_code_kills_old_code(self):
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        old = self.mail.last_code()
        self.clock.t += 31
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        new = self.mail.last_code()
        if old != new:
            self.assertEqual(err(self.svc.verify_otp, "emma@x.com", old).code, "invalid_code")
        self.assertTrue(self.svc.verify_otp("emma@x.com", new)["token"])

    def test_sms_whatsapp_not_faked(self):
        self.assertEqual(err(self.svc.send_otp, "emma@x.com", "verify", "sms", "1.1.1.1").status, 501)

    # --- forgot password
    def test_reset_unknown_email_same_response_no_mail(self):
        r = self.svc.send_otp("ghost@x.com", "reset", "email", "1.1.1.1")
        self.assertTrue(r["sent"])
        self.assertEqual(len(self.mail.sent), 0)

    def test_reset_clears_lock_and_signs_out_old_sessions(self):
        token = self.svc.login("emma@x.com", PW, "1.1.1.1")["token"]
        self.assertIsNotNone(self.svc.user_from_token(token))
        for _ in range(4): err(self.svc.login, "emma@x.com", "Wrong1234!", "8.8.8.8")
        self.svc.send_otp("emma@x.com", "reset", "email", "8.8.8.8")
        code = self.mail.last_code()
        self.assertEqual(err(self.svc.reset_password, "emma@x.com", code, "weak").code, "weak_password")
        self.svc.reset_password("emma@x.com", code, "NewPass2026!")
        self.assertIsNone(self.svc.user_from_token(token))  # old session is dead
        self.assertTrue(self.svc.login("emma@x.com", "NewPass2026!", "8.8.8.8")["token"])
        self.assertEqual(err(self.svc.login, "emma@x.com", PW, "8.8.8.8").code, "wrong_credentials")

    def test_verify_code_cannot_be_used_to_reset(self):
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        code = self.mail.last_code()
        self.assertEqual(err(self.svc.reset_password, "emma@x.com", code, "NewPass2026!").code, "invalid_code")

    # --- tokens and profile
    def test_tampered_token_rejected(self):
        t = self.svc.login("emma@x.com", PW, "1.1.1.1")["token"]
        self.assertIsNone(self.svc.user_from_token(t[:-3] + "abc"))
        self.assertIsNone(self.svc.user_from_token("not.a.token"))

    def test_profile_update_validated(self):
        row = self.svc._user("emma@x.com")
        self.assertEqual(err(self.svc.update_profile, row, {"preferredName": "<script>"}).code, "invalid_preferred_name")
        self.assertEqual(err(self.svc.update_profile, row, {"country": "<b>NG</b>"}).code, "invalid_country")
        u = self.svc.update_profile(row, {"preferredName": "Emmy", "country": "Nigeria", "evil": "x", "dailyMinutes": 10})
        self.assertEqual((u["preferredName"], u["country"]), ("Emmy", "Nigeria"))
        self.assertNotIn("evil", u)  # unknown fields are ignored


class DatabaseLayer(unittest.TestCase):
    def test_all_queries_are_postgres_safe(self):
        """No PostgreSQL server here, so check the SQL text itself: only ? placeholders, no % signs,
        no SQLite-only syntax, and no reserved column names."""
        src = open(os.path.join(os.path.dirname(__file__), "..", "app", "service.py")).read()
        queries = re.findall(r'execute\(\s*"([^"]+)"', src)
        self.assertGreater(len(queries), 15)
        for q in queries:
            self.assertNotIn("%", q)
            self.assertNotIn("INSERT OR", q.upper())
            self.assertNotIn("AUTOINCREMENT", q.upper())
            self.assertIsNone(re.search(r"\bat\b", q))
        self.assertIn("BIGSERIAL PRIMARY KEY", db.POSTGRES_SCHEMA)
        self.assertNotIn("AUTOINCREMENT", db.POSTGRES_SCHEMA)

    def test_refusal_keeps_counters_but_crash_rolls_back(self):
        svc, _, _ = make()
        svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        err(svc.login, "emma@x.com", "Wrong1234!", "1.1.1.1")  # a refusal: the failed try MUST be saved
        self.assertEqual(svc.db.execute("SELECT fails FROM lockouts").fetchone()["fails"], 1)
        try:
            with svc._tx():
                svc.db.execute("DELETE FROM users")
                raise RuntimeError("crash")
        except RuntimeError:
            pass
        self.assertEqual(svc.db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"], 1)  # rolled back


class Social(unittest.TestCase):
    def setUp(self):
        self.svc, self.clock, self.mail = make()

    def test_new_google_user_is_created_and_verified(self):
        r = self.svc.oauth_login("google", "g1", "New.Person@Gmail.com", True, "New Person")
        self.assertEqual((r["user"]["email"], r["user"]["verified"], r["user"]["name"]), ("new.person@gmail.com", True, "New Person"))
        again = self.svc.oauth_login("google", "g1", "changed@gmail.com", True, "x")  # same identity, same account
        self.assertEqual(again["user"]["id"], r["user"]["id"])

    def test_social_account_cannot_log_in_with_a_password(self):
        self.svc.oauth_login("google", "g1", "p@x.com", True, "Pat")
        self.assertEqual(err(self.svc.login, "p@x.com", "Anything123!", "1.1.1.1").code, "wrong_credentials")

    def test_links_to_existing_verified_account_by_verified_email(self):
        self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1"); self.svc.verify_otp("emma@x.com", self.mail.last_code())
        a = self.svc.login("emma@x.com", PW, "1.1.1.1")
        b = self.svc.oauth_login("linkedin", "li9", "emma@x.com", True, "Emma")
        self.assertEqual(a["user"]["id"], b["user"]["id"])
        self.assertTrue(self.svc.login("emma@x.com", PW, "1.1.1.1")["token"])  # password still works

    def test_prehijack_protection(self):
        """An attacker signs up with the victim's email first. When the real owner signs in with Google,
        the attacker's password must stop working."""
        self.svc.signup("Attacker", "victim@x.com", PW, "6.6.6.6")
        r = self.svc.oauth_login("google", "victim-google", "victim@x.com", True, "Victim")
        self.assertTrue(r["user"]["verified"])
        self.assertEqual(err(self.svc.login, "victim@x.com", PW, "6.6.6.6").code, "wrong_credentials")

    def test_unverified_provider_email_never_links(self):
        self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        self.assertEqual(err(self.svc.oauth_login, "facebook", "fb1", "emma@x.com", False, "Emma").code, "exists")

    def test_facebook_new_user_must_still_verify_email(self):
        r = self.svc.oauth_login("facebook", "fb2", "fbuser@x.com", False, "Fb User")
        self.assertFalse(r["user"]["verified"])

    def test_no_email_and_bad_names(self):
        self.assertEqual(err(self.svc.oauth_login, "facebook", "fb3", "", False, "No Email").code, "no_email")
        r = self.svc.oauth_login("google", "g7", "cool.kid@x.com", True, "<script>alert(1)</script> 123")
        self.assertNotIn("<", r["user"]["name"])
        self.assertGreaterEqual(len(r["user"]["name"]), 2)

    def test_login_code_is_one_use_and_expires(self):
        uid = self.svc.oauth_login("google", "g1", "p@x.com", True, "Pat")["user"]["id"]
        code = self.svc.issue_login_code(uid)
        self.assertTrue(self.svc.exchange_login_code(code)["token"])
        self.assertEqual(err(self.svc.exchange_login_code, code).code, "invalid_code")
        code2 = self.svc.issue_login_code(uid)
        self.clock.t += 61
        self.assertEqual(err(self.svc.exchange_login_code, code2).code, "invalid_code")
        self.assertEqual(err(self.svc.exchange_login_code, "made-up").code, "invalid_code")

    def test_state_and_urls(self):
        st = Settings(secret_key="k" * 32, google_client_id="id", google_client_secret="sec", public_api_url="https://api.example.com")
        self.assertEqual(oauth.enabled(st), {"google": True, "facebook": False, "linkedin": False})
        state = oauth.make_state(st, "google", "nonce1", 1_800_000_000)
        self.assertFalse(oauth.read_state(st, state, "google", "other-nonce"))   # another browser
        self.assertFalse(oauth.read_state(st, state, "facebook", "nonce1"))      # wrong provider
        self.assertFalse(oauth.read_state(st, state + "x", "google", "nonce1"))  # tampered
        self.assertFalse(oauth.read_state(st, state, "google", ""))              # no cookie
        url = oauth.authorize_url(st, "google", state)
        self.assertIn("redirect_uri=https%3A%2F%2Fapi.example.com%2Fapi%2Fauth%2Foauth%2Fgoogle%2Fcallback", url)
        self.assertIn("client_id=id", url)


if __name__ == "__main__":
    unittest.main(verbosity=2)
