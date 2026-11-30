# 06. Retention and Deletion Schedule

We keep personal data only as long as we need it (NDPA storage limitation). Values in [brackets] are proposals for management to confirm.

| Data | Where | Kept for | Then |
|---|---|---|---|
| Account (name, email, password hash, profile, progress) | Database | While the account is open; [24] months after the last sign in (email warning first) | Deleted |
| Sign in codes (hashed) | Database | 5 minutes live; expired or used rows removed within 24 hours | Deleted |
| One-time social sign in codes | Database | 60 seconds | Deleted |
| Password-guessing and rate-limit records (include network address) | Database | 24 hours (the app removes older rows every time it checks a limit) | Deleted |
| Account lock records | Database | Until the lock ends or the account is deleted | Deleted |
| Social sign in links (provider and ID) | Database | While the account is open | Deleted with the account |
| Reports ("Report a mistake") | Database | [24] months | Deleted or made anonymous |
| Server logs (no passwords or codes) | Host | 90 days | Deleted |
| Database backups | Host | [35] days | Overwritten. Deleted accounts disappear from backups by then |
| Guest progress | The user's own device | Until they clear the browser | Not held by us |
| Incident logs and DPO records | Secure folder | 5 years | Reviewed, then deleted |
| Records the law requires (tax, contracts) | Finance | As the law says | Deleted |

## Deleting an account
- By the user: Settings > Delete my account (needs password). Removes the account, social links, codes, lock records and reports in one step.
- By us on request: after identity check (05). Done within 30 days.
- Inactive accounts: a monthly job lists accounts with no sign in for [24] months, emails the owner, and deletes those that do not return within 30 days.

## Clean-up jobs to schedule (when deployed)
1. Daily: delete expired and used sign in codes and expired login codes.
2. Monthly: inactive account notice and deletion.
3. Quarterly: restore a backup into a test database to prove it works, then destroy it.
