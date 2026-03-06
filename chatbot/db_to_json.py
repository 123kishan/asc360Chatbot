import psycopg2
import json
import os

conn = psycopg2.connect(
    host="localhost",
    database="asc360_db",
    user="postgres",
    password="postgres123",
    port="5432"
)

cursor = conn.cursor()

knowledge_dir = os.path.join(os.path.dirname(__file__), "knowledge")

def export_table(query, file_name):
    cursor.execute(query)
    rows = cursor.fetchall()

    data = {}
    for q, a in rows:
        data[q] = a

    path = os.path.join(knowledge_dir, file_name)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    print(f"{file_name} updated")


# FAQ
export_table(
    "SELECT question, answer FROM faqs",
    "faq.json"
)

# Services
# export_table(
#     "SELECT service_name, description FROM services",
#     "services.json"
# )

# # Packages
# export_table(
#     "SELECT package_name, details FROM packages",
#     "packages.json"
# )

cursor.close()
conn.close()