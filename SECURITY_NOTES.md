# Security Test Notes

All tests were run against my own local instance with synthetic data only.

## Milestone 2: Upload endpoint (date: 2026-11-29)
| Test | Expected | Result | Fixed? |
|---|---|---|---|
| Upload a .txt file | 400 "Only .csv files are allowed" | (write what happened) | |
| Upload a .txt file renamed to .csv | Rejected or "Could not parse CSV" | (write what happened) | |
| CSV missing the age column | 400 "Missing columns" | (write what happened) | |
| age value is "abc" | 422, not a crash | (write what happened) | |
| File larger than 5 MB | 413 "File too large" | (write what happened) | |

## Milestone 3: Encryption and file download
| Test | Expected | Result | Fixed? |
|---|---|---|---|
| Open the .enc file in an editor | Unreadable, no patient data visible | (write what happened) | |
| GET /files/{valid id} | Readable CSV returned | (write what happened) | |
| GET /files/not-a-uuid | 400 "Invalid file id" | (write what happened) | |
| GET /files/..%2F..%2F.env (path traversal attempt) | 400 or 404, .env never returned | (write what happened) | |
| Change a few characters in an .enc file, then request it | Decryption error, no data returned | (write what happened) | |

## Authentication and roles (Milestone 4)
| Test | Expected | Result | Fixed? |
|---|---|---|---|
| GET /files/{id} with no token | 401 | (write what happened) | |
| Login with wrong password | 401, generic message | (write what happened) | |
| Login with a username that doesn't exist | 401, same message as wrong password | (write what happened) | |
| Researcher calls POST /deidentify | 403 "Not allowed for your role" | (write what happened) | |
| Admin uploads a CSV | 200 with a file_id | (write what happened) | |
| Researcher downloads that file | 200, de-identified CSV | (write what happened) | |
| Token with a few characters changed | 401 | (write what happened) | |
| Expired token | 401 | (write what happened) | |
| Token signed with a different key | 401 | (write what happened) | |

## Audit log (Milestone 5)
| Test | Expected | Result | Fixed? |
|---|---|---|---|
| Failed login appears in GET /audit | Entry with success = false | (write what happened) | |
| Successful login appears | Entry with success = true | (write what happened) | |
| Upload and download appear | Entries with username and file_id | (write what happened) | |
| Researcher's denied upload appears | Entry "access_denied" | (write what happened) | |
| Researcher calls GET /audit | 403 | (write what happened) | |
| Try DELETE or UPDATE on audit.db directly | Blocked by trigger | (write what happened) | |
| Username containing a newline | Stored without the newline | (write what happened) | |


## Automated tests
- `python -m pytest`: 
11 passed in 0.90s


## Open issues
- No authentication or HTTPS yet.
- Keys live in `.env` on the same machine.