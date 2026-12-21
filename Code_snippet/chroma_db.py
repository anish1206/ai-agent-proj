import chromadb

chroma = chromadb.PersistentClient(path="./chroma_db_storage")

company_collection = chroma.get_or_create_collection(
    name="temp_company"
)

# upsert will do both insertion and old embedding updations
company_collection.upsert(
    ids=["c0", "c1", "c2"],
    documents=[
        "Medical Policy - Maternity & WellnessMaternity expenses are covered up to $75,000 after 9 months of continuous coverage.Annual preventive health check-ups and tele-consultation are included.",
        "Leave Policy - Sick Leave. Employees get 12 paid sick leaves per year. Sick leave of more than 2 consecutive days requires a medical certificate.",
        "Leave Policy - Annual & Earned Leave. Full-time employees accrue 1.5 days of earned leave per month (18 days per year)."
    ],
)

results = company_collection.query(
    query_texts=["What is the sick leave policy"],
    n_results=2
)

print(results)