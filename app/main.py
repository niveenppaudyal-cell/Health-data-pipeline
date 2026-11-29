import io
import os
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from app.deidentify import deidentify

load_dotenv()
SECRET = os.environ["PIPELINE_SECRET"].encode()
MAX_BYTES = 5 * 1024 * 1024          # 5 MB limit
REQUIRED_COLUMNS = {"patient_id", "age", "birth_date"}

app = FastAPI(title="Health Data Pipeline")

@app.post("/deidentify")
async def deidentify_upload(file: UploadFile = File(...)):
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

    return Response(
        content=clean.to_csv(index=False),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="deidentified.csv"'},
    )