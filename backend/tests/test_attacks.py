from test_service import PW, err, make
from app.service import ApiError
from app import security
import jwt
import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


WRONG = "Wrong1234!"


class AttackTests(unittest.TestCase):
    def setUp(self):
        self.svc, self.clock, self.mail = make()
        self.emma = self.svc.signup("Emma Test", "emma@x.com", PW, "1.1.1.1")
        self.vic = self.svc.signup("Vic Tim", "vic@x.com", PW, "1.1.1.2")
        self.key = self.svc.s.secret_key

    def emma_row(self):
        return self.svc._user("emma@x.com")

    def send_code(self, email, purpose="verify"):
        self.clock.t += 40
        self.svc.send_otp(email, purpose, "email", "2.2.2.2")
        return self.mail.last_code()

    def test_forged_tokens_are_rejected(self):
        uid = str(self.vic["user"]["id"])
        soon = self.clock() + 3600
        tokens = [
            jwt.encode({"sub": uid, "tv": 0, "exp": soon},
                       "wrong-secret", algorithm="HS256"),
            jwt.encode({"sub": uid, "tv": 0, "exp": soon},
                       self.key, algorithm="HS512"),
            jwt.encode({"sub": uid, "tv": 0, "exp": int(
                time.time()) - 10}, self.key, algorithm="HS256"),
            jwt.encode({"sub": uid, "tv": 99, "exp": soon},
                       self.key, algorithm="HS256"),
            jwt.encode({"sub": uid, "exp": soon}, self.key, algorithm="HS256"),
            jwt.encode({"sub": "1 OR 1=1", "tv": 0, "exp": soon},
                       self.key, algorithm="HS256"),
            "",
            "a.b.c",
            "A" * 100000,
        ]
        for token in tokens:
            self.assertIsNone(self.svc.user_from_token(token))

    def test_logout_and_delete_kill_the_token(self):
        token = self.vic["token"]
        self.assertIsNotNone(self.svc.user_from_token(token))
        self.svc.logout(self.svc._user("vic@x.com"))
        self.assertIsNone(self.svc.user_from_token(token))

        self.svc.delete_account(self.svc._user("vic@x.com"), PW)
        self.assertIsNone(self.svc.user_from_token(self.vic["token"]))

    def test_unverified_account_is_blocked_until_verified(self):
        self.assertIsNone(self.svc.user_from_token(
            self.emma["token"], verified_only=True))
        code = self.send_code("emma@x.com")
        session = self.svc.verify_otp("emma@x.com", code)
        self.assertIsNotNone(self.svc.user_from_token(
            session["token"], verified_only=True))

    def test_profile_update_cannot_change_protected_fields(self):
        before = self.emma_row()
        self.svc.update_profile(
            before,
            {"verified": 1, "pw": "x", "id": 999,
                "email": "evil@x.com", "is_admin": True, "bio": "hi"},
        )
        after = self.emma_row()
        self.assertEqual(after["verified"], 0)
        self.assertEqual(after["pw"], before["pw"])
        self.assertEqual(after["id"], before["id"])
        self.assertEqual(after["email"], "emma@x.com")
        self.assertNotIn("is_admin", after["profile"])

    def test_bad_profile_values_are_refused(self):
        bad_patches = [
            {"dailyMinutes": 10**30},
            {"dailyMinutes": "10"},
            {"path": "../../etc/passwd"},
            {"phone": "+234" + "1" * 40},
            {"country": "<script>"},
            {"preferredName": "Eve\r\nBcc: a@b.com"},
            {"name": "A\x00B"},
        ]
        for patch in bad_patches:
            self.assertEqual(err(self.svc.update_profile,
                             self.emma_row(), dict(patch)).status, 422)

    def test_bad_signup_names_and_emails_are_refused(self):
        names = ["Eve\r\nBcc: a@b.com",
                 "<script>alert(1)</script>", "Robert'); DROP TABLE users;--"]
        for name in names:
            self.assertEqual(
                err(self.svc.signup, name, "n@x.com", PW, "9.9.9.9").status, 422)

        emails = ["a@x.com\r\nBcc: z@z.com",
                  "a@x.com\x00.evil.com", "a b@x.com", "a@@x.com", "a@x"]
        for email in emails:
            self.assertEqual(err(self.svc.signup, "Eve Hacker",
                             email, PW, "9.9.9.9").status, 422)

    def test_email_case_and_spaces_cannot_make_a_second_account(self):
        for email in ["EMMA@X.COM", "  emma@x.com  ", "Emma@x.com"]:
            self.assertEqual(err(self.svc.signup, "Eve Hacker",
                             email, PW, "9.9.9.9").status, 409)

    def test_account_locks_even_with_email_variants(self):
        for email in ["emma@x.com", "EMMA@x.com", " emma@x.com", "Emma@X.com"]:
            err(self.svc.login, email, WRONG, "5.5.5.5")
        self.assertEqual(err(self.svc.login, "emma@x.com",
                         PW, "6.6.6.6").status, 423)

    def test_lock_holds_under_parallel_guessing(self):
        statuses = []

        def guess(i):
            try:
                self.svc.login("emma@x.com", f"Wrong{i:04d}!", f"7.7.7.{i}")
            except ApiError as e:
                statuses.append(e.status)

        threads = [threading.Thread(target=guess, args=(i,))
                   for i in range(40)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertLessEqual(statuses.count(401), 4)
        self.assertEqual(err(self.svc.login, "emma@x.com",
                         PW, "8.8.8.8").status, 423)

    def test_one_address_cannot_try_many_accounts(self):
        for i in range(20):
            err(self.svc.login, f"user{i}@x.com", WRONG, "4.4.4.4")
        self.assertEqual(err(self.svc.login, "user99@x.com",
                         WRONG, "4.4.4.4").status, 429)

    def test_known_and_unknown_accounts_look_the_same(self):
        a = err(self.svc.login, "nobody@x.com", WRONG, "3.3.3.1")
        b = err(self.svc.login, "vic@x.com", WRONG, "3.3.3.2")
        self.assertEqual((a.status, a.code, a.message),
                         (b.status, b.code, b.message))

        a = self.svc.send_otp("nobody@x.com", "reset", "email", "3.3.3.3")
        b = self.svc.send_otp("vic@x.com", "reset", "email", "3.3.3.4")
        self.assertEqual(a, b)

    def test_code_cannot_be_reused_or_used_for_another_purpose(self):
        code = self.send_code("emma@x.com", "reset")
        self.assertEqual(
            err(self.svc.verify_otp, "emma@x.com", code).status, 400)

        self.svc.reset_password("emma@x.com", code, "Newpass2026!")
        self.assertEqual(err(self.svc.reset_password,
                         "emma@x.com", code, "Another2026!").status, 400)

    def test_code_guessing_stops_after_five_tries(self):
        good = self.send_code("emma@x.com")
        wrong = "000000" if good != "000000" else "111111"
        for _ in range(5):
            err(self.svc.verify_otp, "emma@x.com", wrong)
        self.assertEqual(
            err(self.svc.verify_otp, "emma@x.com", good).status, 400)

    def test_bad_code_formats_are_refused(self):
        self.send_code("emma@x.com")
        for code in ["", "12345", "1234567", "12345a", "123 456", None, "1' OR '1'='1"]:
            self.assertIn(err(self.svc.verify_otp, "emma@x.com",
                          code).status, (400, 422))

    def test_expired_code_is_refused(self):
        code = self.send_code("emma@x.com")
        self.clock.t += 301
        self.assertEqual(
            err(self.svc.verify_otp, "emma@x.com", code).status, 400)

    def test_email_bombing_is_capped(self):
        sent = 0
        for _ in range(30):
            self.clock.t += 31
            try:
                self.svc.send_otp("vic@x.com", "reset", "email", "2.2.2.2")
                sent += 1
            except ApiError:
                pass
        self.assertLessEqual(sent, 5)

    def test_stolen_session_cannot_guess_the_password(self):
        row = self.emma_row()
        for _ in range(5):
            err(self.svc.delete_account, row, WRONG)
        self.assertEqual(err(self.svc.delete_account, row, PW).status, 429)

    def test_login_code_cannot_be_replayed_or_expired(self):
        uid = int(self.vic["user"]["id"])

        code = self.svc.issue_login_code(uid)
        self.svc.exchange_login_code(code)
        self.assertEqual(err(self.svc.exchange_login_code, code).status, 400)

        late_code = self.svc.issue_login_code(uid)
        self.clock.t += 61
        self.assertEqual(
            err(self.svc.exchange_login_code, late_code).status, 400)

        for bad in ["", "a", "' OR 1=1 --", "A" * 5000]:
            self.assertEqual(
                err(self.svc.exchange_login_code, bad).status, 400)

    def test_social_login_cannot_take_over_account_with_unverified_email(self):
        e = err(self.svc.oauth_login, "facebook", "fb-1",
                "vic@x.com", False, "Mallory Evil")
        self.assertEqual(e.status, 409)
        self.assertTrue(security.verify_password(
            PW, self.svc._user("vic@x.com")["pw"]))

    def test_old_rows_are_purged(self):
        for i in range(30):
            err(self.svc.login, f"u{i}@x.com", WRONG, f"10.0.0.{i}")
        self.clock.t += 2 * 86400
        self.svc.purge()
        count = self.svc.db.execute(
            "SELECT COUNT(*) AS n FROM events").fetchone()["n"]
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
