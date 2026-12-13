## Security Test Notes

All tests were run against my own local instance with synthetic data only (no real patient data). Results below come from scripts/security_check.py, which runs every check against a throwaway copy of the app (temporary user and audit databases, temporary encryption key) and prints what the server actually returned. Re-run it any time with python -m scripts.security_check.

Last full run: 2026-12-13. Result: 27 of 27 checks passed.

## Milestone 2: Upload endpoint (date: 2026-11-29)
Test	Expected	Result	Fixed?
Upload a .txt file	400 "Only .csv files are allowed"	Got 400. Rejected by the extension check before the file is parsed.	No fix needed
Upload a binary file renamed to .csv	Rejected or "Could not parse CSV"	Got 400 "Could not parse CSV". The extension check alone is not enough; the parse step is the real defence.	No fix needed
CSV missing the age column	400 "Missing columns"	Got 400 and the message lists the missing column names.	No fix needed
age value is "abc"	422, not a crash	Got 422. The ValueError from age_band is caught and turned into a clean error, no stack trace shown to the client.	No fix needed
File larger than 5 MB	413 "File too large"	Got 413. The server reads at most 5 MB + 1 byte, so a huge upload cannot fill memory.	No fix needed
## Milestone 3: Encryption and file download
Test	Expected	Result	Fixed?
Read the stored .enc bytes	Unreadable, no patient data visible	Neither "1992" nor "Dengue" appears in the stored bytes; the file is Fernet ciphertext.	No fix needed
GET /files/{valid id}	Readable CSV returned	Got 200 with the de-identified CSV (age bands, birth year only, no name/phone/address).	No fix needed
GET /files/not-a-uuid	400 "Invalid file id"	Got 400.	No fix needed
GET /files/..%2F..%2F.env (path traversal attempt)	400 or 404, .env never returned	Got 404. The encoded slashes stop the request from matching the route at all, and the UUID check is a second layer if it ever did match. .env is never read.	No fix needed
Flip one byte inside an .enc file, then request it	Decryption error, no data returned	Got 500 "File could not be decrypted" and no CSV content. Fernet's integrity check caught the change.	Partly: see "Issues found" (status code and logging)
## Milestone 4: Authentication and roles 
Test	Expected	Result	Fixed?
GET /files/{id} with no token	401	Got 401.	No fix needed
Login with wrong password	401, generic message	Got 401 "Incorrect username or password".	No fix needed
Login with a username that doesn't exist	401, same message as wrong password	Got 401 and the response body was identical to the wrong-password one, so an attacker cannot tell which usernames exist.	No fix needed
Researcher calls POST /deidentify	403 "Not allowed for your role"	Got 403.	No fix needed
Admin uploads a CSV	200 with a file_id	Got 200 with a UUID file_id.	No fix needed
Researcher downloads that file	200, de-identified CSV	Got 200 with the de-identified CSV.	No fix needed
Token with its last characters changed	401	Got 401. The signature no longer matches.	No fix needed
Expired token	401	Got 401.	No fix needed
Token signed with a different key	401	Got 401. A forged "admin" token is rejected.	No fix needed

## Audit log (Milestone 5)
Test	Expected	Result	Fixed?
Failed login appears in GET /audit	Entry with success = false	Entry present with action "login", success false.	No fix needed
Successful login appears	Entry with success = true	Entry present with success true.	No fix needed
Upload and download appear	Entries with username and file_id	Both present: the upload by the admin, the download by the researcher, each with the file_id as target.	No fix needed
Researcher's denied upload appears	Entry "access_denied"	Entry present for the researcher.	No fix needed
Researcher calls GET /audit	403	Got 403. Only admins can read the log.	No fix needed
DELETE on audit.db directly	Blocked by trigger	Blocked: SQLite raised "audit log is append-only".	No fix needed
UPDATE on audit.db directly	Blocked by trigger	Blocked with the same error.	No fix needed
Username containing a newline	Stored without the newline	Stored with the newline replaced by a space, so a fake log line cannot be injected.	No fix needed
Automated tests
python -m pytest: 11 passed in 0.90s (update this line after running python -m pytest -v; the count should grow as test files are added)
python -m scripts.security_check: 27 of 27 checks passed
Issues found and what I learned
IndentationError in auth.py after adding the audit call to require_role. Cause: inconsistent indentation. Fixed by re-indenting with 4 spaces. Lesson: set the editor to "Indent using spaces".
A tampered stored file returns 500. The data is protected, but 500 means "server bug", and the event is not written to the audit log. A tampered file is a security event, so it should log something like integrity_failure and return a clearer status. Planned improvement.
Path traversal returned 404, not 400. It is safe either way, but it showed me that the web framework already blocks encoded slashes, and my UUID check is defence in depth rather than the only barrier.
Swagger's Authorize popup shows client_id and client_secret. My login ignores them. They are part of the OAuth2 form standard, not a vulnerability.
Roles are read from the database on every request, not trusted from the token. This means demoting or deleting a user takes effect immediately, even if they hold a valid token.
Open issues
No rate limiting on /login, so passwords can be brute-forced.
No HTTPS, so tokens could be sniffed on an untrusted network.
Tokens cannot be revoked before they expire (30 minutes).
Keys (PIPELINE_SECRET, FILE_ENCRYPTION_KEY, JWT_SECRET) live in .env on the same machine as the data. Someone with full access to the machine gets both.
audit.db could be replaced, or its triggers dropped, by someone with direct file access. A real system would ship logs to a separate write-only server.
Integrity failures on stored files are not audited (see above).
No k-anonymity check yet, so rare combinations of age band, birth year and diagnosis could still allow re-identification. Planned for Milestone 6