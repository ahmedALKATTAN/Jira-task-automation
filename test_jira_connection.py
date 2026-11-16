
import os
import requests
from dotenv import load_dotenv

load_dotenv()

cloud_id = os.getenv("JIRA_CLOUD_ID", "").strip()
email = os.getenv("JIRA_EMAIL", "").strip()
token = os.getenv("JIRA_API_TOKEN", "").strip()


if not all([cloud_id, email, token]):
    print("ERROR: Missing Jira configuration in .env")
    raise SystemExit(1)

url = (
    f"https://api.atlassian.com/ex/jira/"
    f"{cloud_id}/rest/api/3/myself"
)

print("Starting Jira connection test...")

try:
    response = requests.get(
        url,
        auth=(email, token),
        headers={"Accept": "application/json"},
        timeout=20,
    )

    print("HTTP Status:", response.status_code)

    if response.status_code == 200:
        print("SUCCESS: Jira authentication works!")

    elif response.status_code == 401:
        print("ERROR: Authentication failed.")
        print("Check account email, token, and scopes.")

    elif response.status_code == 403:
        print("ERROR: Access denied.")
        print("Check Jira permissions and token scopes.")

    elif response.status_code == 404:
        print("ERROR: Jira resource not found.")
        print("Verify the Cloud ID and API endpoint.")

    else:
        print("Unexpected HTTP status.")

except requests.RequestException as error:
    print("Network request failed.")
    print("Error type:", type(error).__name__)
