import hmac
import hashlib
import pandas as pd

DIRECT_IDENTIFIERS = ["name", "phone", "address"]

def pseudonymize(value: str, secret_key: bytes) -> str:
    """Same input + same key -> same pseudonym. Cannot be reversed without the key."""
    return hmac.new(secret_key, value.encode(), hashlib.sha256).hexdigest()[:12]

def age_band(age: int) -> str:
    low = (int(age) // 10) * 10
    return f"{low}-{low + 9}"

def deidentify(df: pd.DataFrame, secret_key: bytes) -> pd.DataFrame:
    out = df.drop(columns=DIRECT_IDENTIFIERS, errors="ignore").copy()
    out["patient_id"] = out["patient_id"].astype(str).apply(lambda x: pseudonymize(x, secret_key))
    out["age"] = out["age"].apply(age_band)
    out["birth_date"] = pd.to_datetime(out["birth_date"]).dt.year
    return out