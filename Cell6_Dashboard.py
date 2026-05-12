import requests
import streamlit as st
import time

CLIENT_ID = "1D0NiL3cR12ibykGsukSNeX0aN5118Uh6nOjPKZk"
CLIENT_SECRET = "8yqIuZx5BO34NUVtoPMkyUshh05W0X5xvCSvkibCYuxk6hL4rg5drvka7FR9OcGNAwgsAI9ry6I45RoxsA5lWZyz5OZiIAIxNqp7Hi32mEN0MZ8jOqjEE1F1Z70jnCj0"
# GROUP_ID = "a04551da-9541-4bf8-adfa-10f012e71c9f"
TARGET_PRINTERS = ['Form4L-GentleHyena', 'Form4L-CandidNarwhal', 'Form4L-AquaDolphin', 'Form4L-GentleWildcat', 'Form4L-KhakiCoyote', 'Form4L-FocalGull', 'Form4L-RarePipit', 'Form4L-SportyHare', 'Form4L-HonestNestling', 'Form4L-QuickFox', 'Form4L-UnknownOx', 'Form4L-CalicoKestrel']

# Pulling printer status, from this example: https://github.com/Formlabs/formlabs-api-python/blob/main/examples/hello-web-api.py

def login_and_get_access_token():
    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
    }
    response = requests.request(
        "POST",
        "https://api.formlabs.com/developer/v1/o/token/",
        data=payload,
        headers=headers,
    )
    response.raise_for_status()
    access_token = response.json()["access_token"]
    return access_token


def request_all_printers_status(access_token):
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.request(
        "GET", "https://api.formlabs.com/developer/v1/printers/", headers=headers
    )
    response.raise_for_status()
    return response.json()


def output_printer_status(printers_status_json):
    print("Status of all printers:")
    for printer in printers_status_json:
        serial = printer.get("serial")
        if TARGET_PRINTERS and serial not in TARGET_PRINTERS:
            continue

        # Safely extract status using .get() to prevent KeyError if a printer is offline/unreachable
        status = printer.get("printer_status", {}).get("status", "Unknown")
        print(f"{serial}: {status}")


if __name__ == "__main__":
    if not CLIENT_ID or not CLIENT_SECRET:
        raise ValueError(
            "Please set CLIENT_ID and CLIENT_SECRET with your API client credentials"
        )
    access_token = login_and_get_access_token()
    status_data = request_all_printers_status(access_token)
    output_printer_status(status_data)
