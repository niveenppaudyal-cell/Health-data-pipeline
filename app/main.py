from fastapi import Request
from app.audit import log_event, recent_events
from fastapi import Depends
from fastapi.security import OAuth2PasswordRequestForm
from app.auth import authenticate, create_token, require_role
import io
import os
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from app.deidentify import deidentify

import uuid
from pathlib import Path
from cryptography.fernet import InvalidToken
from app.crypto import encrypt_bytes, decrypt_bytes

load_dotenv()
SECRET = os.environ["PIPELINE_SECRET"].encode()
MAX_BYTES = 5 * 1024 * 1024          # 5 MB limit
REQUIRED_COLUMNS = {"patient_id", "age", "birth_date"}

app = FastAPI(title="Health Data Pipeline")

@app.post("/login")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends()):
    ip = request.client.host if request.client else None
    role = authenticate(form.username, form.password)
    if role is None:
        log_event(form.username, "login", None, False, ip)
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    log_event(form.username, "login", None, True, ip)
    return {"access_token": create_token(form.username, role), "token_type": "bearer"}

STORAGE_DIR = Path("storage")
STORAGE_DIR.mkdir(exist_ok=True)

@app.post("/deidentify")
async def deidentify_upload(
    request: Request,
    file: UploadFile = File(...),
    user: dict = Depends(require_role("admin")),
):
    log_event(user["username"], "upload", file_id, True, request.client.host if request.client else None)
    return {"file_id": file_id}

    # 1. Only accept .csv files
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are allowed")

    # 2. Read at most MAX_BYTES + 1, so huge uploads are rejected
    raw = await file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File too large (max 5 MB)")

    # 3. Parse safely
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not parse CSV")

    # 4. Check required columns
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise HTTPException(status_code=400, detail=f"Missing columns: {sorted(missing)}")

    # 5. De-identify, handling bad values
    try:
        clean = deidentify(df, SECRET)
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Invalid values in age or birth_date")

    file_id = str(uuid.uuid4())
    csv_bytes = clean.to_csv(index=False).encode()
    (STORAGE_DIR / f"{file_id}.enc").write_bytes(encrypt_bytes(csv_bytes))
    return {"file_id": file_id}

@app.get("/files/{file_id}")
def get_file(
    request: Request,
    file_id: str,
    user: dict = Depends(require_role("admin", "researcher")),
):
    log_event(user["username"], "download", file_id, True, request.client.host if request.client else None)
    # Only accept real UUIDs: blocks path traversal like ../../.env
    try:
        file_id = str(uuid.UUID(file_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file id")

    path = STORAGE_DIR / f"{file_id}.enc"
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    try:
        data = decrypt_bytes(path.read_bytes())
    except InvalidToken:
        raise HTTPException(status_code=500, detail="File could not be decrypted")

    return Response(content=data, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="deidentified.csv"'})

@app.get("/audit")
def view_audit(user: dict = Depends(require_role("admin"))):
    rows = recent_events(100)
    return [
        {"id": r[0], "ts": r[1], "username": r[2], "action": r[3],
         "target": r[4], "success": bool(r[5]), "ip": r[6]}
        for r in rows
    ]