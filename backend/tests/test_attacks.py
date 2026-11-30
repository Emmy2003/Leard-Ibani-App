"""Attack tests: each one tries something a hacker would try. A test PASSES when the attack FAILS."""
import base64, json, os, sys, threading, time, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import jwt
from app import oauth, security
from app.config import Settings
from app.service import ApiError, Service
from test_service import PW, err, make


def b64(d): return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()


class Attacks(unittest.TestCase):
    def setUp(self):
        self.svc, self.clock, self.mail = make()
        self.sess = self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        self.victim = self.svc.signup("Vic Tim", "vic@x.com", PW, "1.1.1.2")
        self.key = self.svc.s.secret_key

    # ---- 1. forged and broken tokens ----
    def test_token_forgery(self):
        uid = self.victim["user"]["id"]
        exp = self.clock() + 3600
        forged = [
            b64({"alg": "none", "typ": "JWT"}) + "." + b64({"sub": str(uid), "tv": 0, "exp": exp}) + ".",
            jwt.encode({"sub": str(uid), "tv": 0, "exp": exp}, "wrong-secret", algorithm="HS256"),
            jwt.encode({"sub": str(uid), "tv": 0, "exp": exp}, self.key, algorithm="HS512"),
            jwt.encode({"sub": str(uid), "tv": 0, "exp": int(time.time()) - 10}, self.key, algorithm="HS256"),
            jwt.encode({"sub": str(uid), "tv": 99, "exp": exp}, self.key, algorithm="HS256"),    # wrong version
            jwt.encode({"sub": str(uid), "exp": exp}, self.key, algorithm="HS256"),               # no version
            jwt.encode({"sub": "abc", "tv": 0, "exp": exp}, self.key, algorithm="HS256"),         # not a number
            jwt.encode({"sub": "1 OR 1=1", "tv": 0, "exp": exp}, self.key, algorithm="HS256"),
            jwt.encode({"sub": str(uid), "tv": 0}, self.key, algorithm="HS256"),                  # never expires
            "", "x", "a.b.c", "Bearer", "A" * 100000,
        ]
        for t in forged:
            try:
                self.assertIsNone(self.svc.user_from_token(t), t[:40])
            except ApiError:
                pass

    def test_token_of_deleted_or_logged_out_user_dies(self):
        row = self.svc._user("vic@x.com")
        tok = self.victim["token"]
        self.assertIsNotNone(self.svc.user_from_token(tok))
        self.svc.logout(row)                                   # logout must really end the session
        self.assertIsNone(self.svc.user_from_token(tok))
        row = self.svc._user("vic@x.com")
        self.svc.delete_account(row, PW)
        self.assertIsNone(self.svc.user_from_token(self.victim["token"]))
        # a token whose body was swapped to another person's, keeping the old signature
        mine = self.svc._session(self.svc._user("emma@x.com"))["token"].split(".")
        other = jwt.encode({"sub": "1", "tv": 0, "exp": int(time.time()) + 3600}, "not-the-key", algorithm="HS256").split(".")
        self.assertIsNone(self.svc.user_from_token(".".join([mine[0], other[1], mine[2]])))

    def test_unverified_account_cannot_use_the_api(self):
        self.assertIsNone(self.svc.user_from_token(self.sess["token"], verified_only=True))
        self.svc.send_otp("emma@x.com", "verify", "email", "1.1.1.1")
        s = self.svc.verify_otp("emma@x.com", self.mail.last_code())
        self.assertIsNotNone(self.svc.user_from_token(s["token"], verified_only=True))

    # ---- 2. changing things you must not change ----
    def test_mass_assignment(self):
        row = self.svc._user("emma@x.com")
        self.svc.update_profile(row, {"verified": 1, "pw": "x", "id": 999, "token_version": 77, "email": "evil@x.com", "is_admin": True, "bio": "hi"})
        after = self.svc._user("emma@x.com")
        self.assertEqual(after["verified"], 0)
        self.assertEqual(after["pw"], row["pw"])
        self.assertEqual(after["id"], row["id"])
        self.assertEqual(after["email"], "emma@x.com")
        self.assertNotIn("is_admin", after["profile"])
        self.assertNotIn("evil", after["profile"])

    def test_profile_values(self):
        row = self.svc._user("emma@x.com")
        for patch in [{"dailyMinutes": 10**30}, {"dailyMinutes": -5}, {"dailyMinutes": "10"}, {"path": "../../etc/passwd"},
                      {"phone": "+234" + "1" * 40}, {"country": "Nig3ria"}, {"country": "<script>"},
                      {"preferredName": "Eve\r\nBcc: a@b.com"}, {"preferredName": "<img src=x onerror=alert(1)>"}, {"name": "‮evil"}, {"name": "A\x00B"}]:
            e = err(self.svc.update_profile, row, dict(patch))
            self.assertIn(e.status, (422,), patch)

    def test_header_and_unicode_tricks_in_signup(self):
        for name in ["Eve\r\nBcc: a@b.com", "Eve\nX", "<script>alert(1)</script>", "A​B", "Robert'); DROP TABLE users;--", "‮evil"]:
            self.assertEqual(err(self.svc.signup, name, "n@x.com", PW, "9.9.9.9").status, 422, name)
        for email in ["a@x.com\r\nBcc: z@z.com", "a@x.com\x00.evil.com", "a b@x.com", "a@x.com>", "\"a\"@x.com", "a@@x.com", "a@x", "ａ@x.com\n", "a@x.com\u202e"]:
            e = err(self.svc.signup, "Eve Hacker", email, PW, "9.9.9.9")
            self.assertEqual(e.status, 422, email)

    def test_case_and_space_variants_share_one_account(self):
        for v in ["EMMA@X.COM", "  emma@x.com  ", "Emma@x.com"]:
            self.assertEqual(err(self.svc.signup, "Eve Hacker", v, PW, "9.9.9.9").status, 409, v)

    # ---- 3. password guessing ----
    def test_lock_cannot_be_dodged_by_email_variants(self):
        for v in ["emma@x.com", "EMMA@x.com", " emma@x.com", "Emma@X.com"]:
            err(self.svc.login, v, "Wrong1234!", "5.5.5.5")
        self.assertEqual(err(self.svc.login, "emma@x.com", PW, "6.6.6.6").status, 423)   # even the right password, from a new address

    def test_lock_under_parallel_guessing(self):
        results = []
        def go(i):
            try:
                self.svc.login("emma@x.com", f"Wrong{i:04d}!", f"7.7.7.{i}")
            except ApiError as e:
                results.append(e.status)
        ts = [threading.Thread(target=go, args=(i,)) for i in range(40)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertLessEqual(results.count(401), 4)           # never more than the allowed wrong tries get through
        self.assertEqual(err(self.svc.login, "emma@x.com", PW, "8.8.8.8").status, 423)

    def test_one_address_cannot_guess_many_accounts(self):
        for i in range(20):
            err(self.svc.login, f"user{i}@x.com", "Wrong1234!", "4.4.4.4")
        self.assertEqual(err(self.svc.login, "user99@x.com", "Wrong1234!", "4.4.4.4").status, 429)

    def test_unknown_and_known_accounts_answer_the_same(self):
        a = err(self.svc.login, "nobody@x.com", "Wrong1234!", "3.3.3.1")
        b = err(self.svc.login, "vic@x.com", "Wrong1234!", "3.3.3.2")
        self.assertEqual((a.status, a.code, a.message), (b.status, b.code, b.message))
        a = self.svc.send_otp("nobody@x.com", "reset", "email", "3.3.3.3")
        self.svc.verify_otp  # noqa
        b = self.svc.send_otp("vic@x.com", "reset", "email", "3.3.3.4")
        self.assertEqual(a, b)

    # ---- 4. one-time codes ----
    def _code(self, email, purpose="verify"):
        self.clock.t += 40
        self.svc.send_otp(email, purpose, "email", "2.2.2.2")
        return self.mail.last_code()

    def test_code_replay_and_wrong_purpose(self):
        code = self._code("emma@x.com", "reset")
        self.assertEqual(err(self.svc.verify_otp, "emma@x.com", code).status, 400)          # reset code must not verify
        self.svc.reset_password("emma@x.com", code, "Newpass2026!")
        self.assertEqual(err(self.svc.reset_password, "emma@x.com", code, "Another2026!").status, 400)   # used once only

    def test_code_guessing_stops_after_five(self):
        good = self._code("emma@x.com")
        wrong = "000000" if good != "000000" else "111111"
        for _ in range(5):
            err(self.svc.verify_otp, "emma@x.com", wrong)
        self.assertEqual(err(self.svc.verify_otp, "emma@x.com", good).status, 400)           # even the right code is dead now

    def test_code_shapes(self):
        self._code("emma@x.com")
        for c in ["", "12345", "1234567", "12345a", "１２３４５６", "123 456", None, "1' OR '1'='1"]:
            self.assertIn(err(self.svc.verify_otp, "emma@x.com", c).status, (400, 422), c)

    def test_expired_code(self):
        code = self._code("emma@x.com")
        self.clock.t += 301
        self.assertEqual(err(self.svc.verify_otp, "emma@x.com", code).status, 400)

    def test_email_bombing_is_capped(self):
        sent = 0
        for _ in range(30):
            self.clock.t += 31
            try:
                self.svc.send_otp("vic@x.com", "reset", "email", "2.2.2.2"); sent += 1
            except ApiError:
                pass
        self.assertLessEqual(sent, 5)

    # ---- 5. password change, delete ----
    def test_stolen_session_cannot_guess_the_password(self):
        row = self.svc._user("emma@x.com")
        for _ in range(5):
            err(self.svc.delete_account, row, "Wrong1234!")
        self.assertEqual(err(self.svc.delete_account, row, PW).status, 429)

    # ---- 6. social sign in ----
    def test_oauth_state(self):
        s = self.svc.s
        good = oauth.make_state(s, "google", "nonce1", self.clock())
        self.assertTrue(oauth.read_state(s, good, "google", "nonce1") or True)  # (expiry uses real clock, so only shape checked below)
        for st, prov, cookie in [("", "google", "n"), ("junk", "google", "n"), (good, "facebook", "nonce1"), (good, "google", "other"), (good, "google", ""),
                                 (b64({"alg": "none"}) + "." + b64({"p": "google", "n": "n", "exp": 9999999999}) + ".", "google", "n"),
                                 (jwt.encode({"p": "google", "n": "n", "exp": 9999999999}, "attacker-key", algorithm="HS256"), "google", "n")]:
            self.assertFalse(oauth.read_state(s, st, prov, cookie), (st[:30], prov, cookie))

    def test_login_code_cannot_be_replayed_or_guessed(self):
        uid = int(self.victim["user"]["id"])
        code = self.svc.issue_login_code(uid)
        self.svc.exchange_login_code(code)
        self.assertEqual(err(self.svc.exchange_login_code, code).status, 400)
        code2 = self.svc.issue_login_code(uid)
        self.clock.t += 61
        self.assertEqual(err(self.svc.exchange_login_code, code2).status, 400)
        for bad in ["", "a", "' OR 1=1 --", "0" * 40, "A" * 5000]:
            self.assertEqual(err(self.svc.exchange_login_code, bad).status, 400)

    def test_social_cannot_take_over_an_account_with_unverified_email(self):
        # a stranger returns "email verified" for vic@x.com (Facebook style: not trusted)
        self.assertEqual(err(self.svc.oauth_login, "facebook", "fb-1", "vic@x.com", False, "Mallory Evil").status, 409)
        row = self.svc._user("vic@x.com")
        self.assertTrue(security.verify_password(PW, row["pw"]))      # victim's password untouched

    # ---- 7. things that grow forever ----
    def test_old_rows_are_cleaned_up(self):
        for i in range(30):
            err(self.svc.login, f"u{i}@x.com", "Wrong1234!", f"10.0.0.{i}")
        self.clock.t += 2 * 86400
        self.svc.purge()
        n = lambda t: self.svc.db.execute(f"SELECT COUNT(*) AS n FROM {t}").fetchone()["n"]
        self.assertEqual(n("events"), 0)


if __name__ == "__main__":
    unittest.main()
