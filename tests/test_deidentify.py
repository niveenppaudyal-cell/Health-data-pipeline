import pandas as pd
from app.deidentify import deidentify, pseudonymize

KEY = b"test-key"

def sample():
    return pd.DataFrame([{
        "patient_id": "P1000", "name": "Ram Shrestha", "phone": "9841234567",
        "address": "Kathmandu", "age": 34, "birth_date": "1992-05-17",
        "diagnosis": "Dengue",
    }])

def test_direct_identifiers_removed():
    out = deidentify(sample(), KEY)
    for col in ["name", "phone", "address"]:
        assert col not in out.columns

def test_no_identifier_values_leak():
    text = deidentify(sample(), KEY).to_csv()
    assert "Ram Shrestha" not in text
    assert "9841234567" not in text

def test_generalization():
    out = deidentify(sample(), KEY)
    assert out["age"].iloc[0] == "30-39"
    assert out["birth_date"].iloc[0] == 1992

def test_pseudonym_is_consistent_but_hidden():
    assert pseudonymize("P1000", KEY) == pseudonymize("P1000", KEY)
    assert pseudonymize("P1000", KEY) != "P1000"
    assert pseudonymize("P1000", KEY) != pseudonymize("P1000", b"other-key")