# Threat Model: Health Data Pipeline

## What this system does
Researchers upload health datasets (CSV). The system removes or generalizes
identifying information, stores the result encrypted, and serves it back on request.
Only synthetic data is used during development.

## Assets (what we protect)
| Asset | Why it matters |
|---|---|
| Raw patient data (uploaded CSV) | Contains names, phones, addresses |
| De-identified output files | Could still leak identity if re-identified |
| PIPELINE_SECRET | Used to create pseudonyms; leaking it allows linking IDs |
| FILE_ENCRYPTION_KEY | Leaking it exposes every stored file |

## Who might attack (actors)
| Actor | Goal |
|---|---|
| Outsider with network access to the API | Read or upload data without permission |
| Malicious uploader | Crash the server or exploit parsing with crafted files |
| Curious insider (legitimate user) | Access data beyond their role |
| Person who steals or copies the laptop/server disk | Read stored files |

## Threats and mitigations
| # | Threat | Mitigation | Status |
|---|---|---|---|
| 1 | Oversized or non-CSV upload | 5 MB limit, .csv check, safe parsing | Done |
| 2 | Malformed data crashes the app | Column check, error handling returns 400/422 | Done |
| 3 | Direct identifiers leak in shared output | Remove name/phone/address, generalize age and birth date, tests check no leakage | Done |
| 4 | Stolen disk or copied storage folder | Fernet (AES + integrity check) encryption at rest | Done |
| 5 | Tampering with stored files | Fernet detects modification and refuses to decrypt | Done |
| 6 | Path traversal via file_id (e.g. ../../.env) | file_id must be a valid UUID | Done |
| 7 | Anyone can upload and download | Login with Argon2 + JWT, roles | Planned (Milestone 4) |
| 8 | No record of who accessed what | Audit log | Planned (Milestone 5) |
| 9 | Re-identification from rare combinations of age band, year, diagnosis | k-anonymity check | Planned (Milestone 6) |

## Known limitations (honest list)
- Encryption key and secret are stored in `.env` on the same machine as the data.
  Someone with full access to the machine gets both. A real deployment would use a
  separate secrets manager.
- If FILE_ENCRYPTION_KEY is lost, stored files cannot be recovered.
- No authentication yet, so currently any user who can reach the API can use it.
- No HTTPS yet, so traffic is unencrypted outside localhost.
- Uploaded raw data is processed in memory and not stored, but there is no rate
  limiting, so repeated uploads could be used to slow the server.
- Pseudonymization alone does not guarantee anonymity; see threat 9.
- The audit log is append-only through the app and SQLite triggers, but someone with direct access to audit.db could replace the whole file or drop the triggers. Real systems ship logs to a separate write-only server.

## Out of scope (for now)
Physical security, denial-of-service at network level, attacks on the operating system.