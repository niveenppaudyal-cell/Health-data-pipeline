import os
import pandas as pd
from dotenv import load_dotenv
from app.deidentify import deidentify

load_dotenv()
secret = os.environ["PIPELINE_SECRET"].encode()

df = pd.read_csv("data/patients_fake.csv")
clean = deidentify(df, secret)
clean.to_csv("data/patients_deidentified.csv", index=False)
print(clean.head())