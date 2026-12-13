README
 · MD
Health Data Pipeline

A secure data-sharing pipeline for health datasets. An admin uploads a CSV, the system removes and generalizes identifying information, stores the result encrypted, and lets authorized users download it. Every action is recorded in an append-only audit log.

Learning and research project. Uses synthetic data only. It has not been security audited. Do not use it with real patient data.

Built as a security and privacy project in the area of secured health-data sharing.

Features
De-identification: removes name, phone and address; replaces patient IDs with keyed pseudonyms (HMAC-SHA256); generalizes age into 10-year bands and birth date into a year.
Safe uploads: .csv only, 5 MB limit, required-column check, clean 400/413/422 errors.
Encryption at rest: stored files are encrypted with Fernet (AES with an integrity check); tampering is detected.
Authentication and roles: Argon2 password hashing, short-lived JWTs, two roles: admin (upload, download, view audit log) and researcher (download de-identified files only).
Audit log: logins (success and failure), uploads, downloads and denied requests are recorded in a SQLite table that rejects UPDATE and DELETE.
Tests: unit tests for each module plus an end-to-end security check script.
Project structure
app/
  main.py          API routes (/login, /deidentify, /files/{id}, /audit)
  deidentify.py    removal, pseudonymization and generalization
  crypto.py        Fernet encrypt/decrypt helpers
  auth.py          users, Argon2, JWT, role checks
  audit.py         append-only audit log
scripts/
  make_fake_data.py    generates 500 synthetic patients
  run_deidentify.py    de-identifies a CSV from the command line
  create_user.py       creates an admin or researcher account
  security_check.py    runs the attack checks and prints a results table
tests/                 pytest tests
THREAT_MODEL.md        assets, attackers, threats and mitigations
SECURITY_NOTES.md      what I tested against my own system and what I found
Setup (Windows PowerShell)
powershell
git clone https://github.com/YOUR-USERNAME/health-data-pipeline.git
cd health-data-pipeline
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Create your own .env from the example and fill in three different random values:

powershell
copy .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
python -c "import secrets; print(secrets.token_urlsafe(48))"

Use the outputs for PIPELINE_SECRET, FILE_ENCRYPTION_KEY and JWT_SECRET. Never commit .env.

Run
powershell
mkdir data
python scripts\make_fake_data.py        # synthetic data
python -m scripts.create_user           # run twice: one admin, one researcher
uvicorn app.main:app --reload

Open http://127.0.0.1:8000/docs, click Authorize, log in (leave client_id and client_secret empty), then try POST /deidentify as the admin and GET /files/{file_id} as either role.

Test
powershell
python -m pytest -v
python -m scripts.security_check

security_check uses temporary databases and keys, so it never touches your real data.

Security documentation
Threat model: what is protected, from whom, and what is still open
Security notes: tests I ran against my own system and what they showed
Known limitations

No HTTPS, no login rate limiting, no token revocation, keys stored in .env on the same machine, and no re-identification risk check yet. See the threat model for the full list.

Roadmap
[x] De-identification core
[x] Upload API with validation
[x] Encrypted storage
[x] Login and roles
[x] Audit log
[ ] k-anonymity check to warn about re-identifiable rare combinations
[ ] Rate limiting on /login, audit of integrity failures