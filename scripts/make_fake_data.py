import pandas as pd
from faker import Faker
import random

fake = Faker()
rows = []
for i in range(500):
    rows.append({
        "patient_id": f"P{1000+i}",
        "name": fake.name(),
        "phone": fake.phone_number(),
        "address": fake.address().replace("\n", ", "),
        "age": random.randint(1, 90),
        "birth_date": fake.date_of_birth(minimum_age=1, maximum_age=90),
        "diagnosis": random.choice(["Dengue", "Typhoid", "Diabetes", "Hypertension", "Asthma"]),
    })
pd.DataFrame(rows).to_csv("data/patients_fake.csv", index=False)