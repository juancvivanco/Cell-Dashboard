import requests
import streamlit as st
import time
import os

CLIENT_ID = "1D0NiL3cR12ibykGsukSNeX0aN5118Uh6nOjPKZk"
CLIENT_SECRET = "8yqIuZx5BO34NUVtoPMkyUshh05W0X5xvCSvkibCYuxk6hL4rg5drvka7FR9OcGNAwgsAI9ry6I45RoxsA5lWZyz5OZiIAIxNqp7Hi32mEN0MZ8jOqjEE1F1Z70jnCj0"
# GROUP_ID = "a04551da-9541-4bf8-adfa-10f012e71c9f"
TARGET_PRINTERS = ['Form4L-GentleHyena', 'Form4L-CandidNarwhal', 'Form4L-AquaDolphin', 'Form4L-GentleWildcat', 'Form4L-KhakiCoyote', 'Form4L-FocalGull', 'Form4L-RarePipit', 'Form4L-SportyHare', 'Form4L-HonestNestling', 'Form4L-QuickFox', 'Form4L-UnknownOx', 'Form4L-CalicoKestrel']

# Pulling printer status, from this example: https://github.com/Formlabs/formlabs-api-python/blob/main/examples/hello-web-api.py

st.set_page_config(page_title="Simple Print Farm", layout="centered")

@st.cache_data(ttl=3000)
def login_and_get_access_token():
    payload = {
        "grant_type": "client_credentials",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    response = requests.request(
        "POST",
        "https://api.formlabs.com/developer/v1/o/token/",
        data=payload,
        headers=headers,
    )
    response.raise_for_status()
    return response.json()["access_token"]

def request_all_printers_status(access_token):
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.request(
        "GET", "https://api.formlabs.com/developer/v1/printers/", headers=headers
    )
    if response.status_code == 200:
        return response.json()
    else:
        st.error(f"Failed to fetch data. Status code: {response.status_code}")
        return []


# --- UI HELPERS ---
def get_status_emoji(status):
    status = status.lower()
    if "printing" in status or "preparing" in status:
        return "🟢" # Green
    elif "idle" in status or "ready" in status:
        return "🔵" # Blue
    elif "paused" in status or "attention" in status:
        return "🟡" # Yellow
    elif "error" in status or "failed" in status:
        return "🔴" # Red
    return "⚪" # Gray - Offline


@st.fragment(run_every=5)
def display_list():
    try:
        access_token = login_and_get_access_token()
        status_data = request_all_printers_status(access_token)
    except Exception as e:
        st.error(f"Authentication or Connection Error: {e}")
        status_data = []

    st.subheader("Live Printer Status")
    
    for serial in TARGET_PRINTERS:
        printer = next((p for p in status_data if p.get("serial") == serial), None)
        
        if printer:
            status = printer.get("printer_status", {}).get("status", "Unknown")
        else:
            status = "Offline"

        display_name = serial.replace("Form4L-", "")
        emoji = get_status_emoji(status)
        
        st.write(f"{emoji} **{display_name}**: {status}")

def main():
    st.title("Cell 6")

    if not CLIENT_ID or not CLIENT_SECRET:
        st.error("Set CLIENT_ID and CLIENT_SECRET")
        st.stop()

    display_list()

if __name__ == "__main__":
    main()