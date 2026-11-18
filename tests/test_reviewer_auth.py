
import os
import requests
from dotenv import load_dotenv

load_dotenv()

token = os.getenv("APP_REVIEWER_TOKEN")

if not token:
    raise RuntimeError("APP_REVIEWER_TOKEN is missing")

response = requests.get(
    "http://127.0.0.1:8000/jira/pending-drafts/test-id",
    headers={
        "X-Reviewer-Token": token
    },
    timeout=10,
)

print("HTTP Status:", response.status_code)
print("Response:", response.json())
