# A lot of slop so use with caution

import requests
import streamlit as st
import time

CLIENT_ID = st.secrets["CLIENT_ID"]
CLIENT_SECRET = st.secrets["CLIENT_SECRET"]
TARGET_PRINTERS = st.secrets["TARGET_PRINTERS"]

# Pulling printer status, from this example: https://github.com/Formlabs/formlabs-api-python/blob/main/examples/hello-web-api.py

st.set_page_config(page_title="Cell 6 Printer Status", layout="wide")

st.markdown(
    """<style>[data-testid="stStatusWidget"] { visibility: hidden; } [data-testid="stHeader"] { display: none; }</style>""",
    unsafe_allow_html=True
)

def get_new_access_token():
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
        return []

def main():
    st.title("Cell 6")

    if not CLIENT_ID or not CLIENT_SECRET:
        st.error("Set CLIENT_ID and CLIENT_SECRET")
        st.stop()

    try:
        access_token = get_new_access_token()
        last_token_time = time.time()
    except Exception as e:
        st.error(f"Authentication or Connection Error: {e}")
        st.stop()

    dashboard_placeholder = st.empty()

    while True:
        if time.time() - last_token_time > 3000:
            try:
                access_token = get_new_access_token()
                last_token_time = time.time()
            except Exception as e:
                pass 

        status_data = request_all_printers_status(access_token)
        
        with dashboard_placeholder.container():
            st.subheader("Live Printer Status")
            
            for row in range(3):
                cols = st.columns(4)
                
                for col_idx in range(4):
                    printer_index = (row * 4) + col_idx
                    
                    if printer_index < len(TARGET_PRINTERS):
                        serial = TARGET_PRINTERS[printer_index]
                        
                        printer = next((p for p in status_data if p.get("serial") == serial), None)
                        
                        status = "Offline"
                        time_text = ""
                        
                        if printer:
                            p_status = printer.get("printer_status", {})
                            status = p_status.get("status", "Unknown")
                            
                            # Safely get current_run
                            current_run = p_status.get("current_print_run") or {}
                            run_status = current_run.get("status", "").upper()
                            
                            # --- THE FIX: Hardware Build Plate Sensor ---
                            # Check if there is a finished print sitting on the build plate
                            bp_contents = p_status.get("build_platform_contents", "")
                            if bp_contents == "BUILD_PLATFORM_CONTENTS_POST_PRINT":
                                status = "Print Complete"
                            # Otherwise, check the active run status for other overrides
                            elif run_status in ["PREHEAT", "PRECOAT", "POSTCOAT", "PREPRINT"]:
                                status = "Preparing"
                            elif run_status == "WAITING_FOR_RESOLUTION":
                                status = "Attention"
                            elif run_status in ["ABORTED", "ERROR"]:
                                status = "Error"

                            # Extract Time Remaining if available
                            time_ms = current_run.get("estimated_time_remaining_ms")
                            if time_ms:
                                hours = time_ms // 3600000
                                minutes = (time_ms % 3600000) // 60000
                                time_text = f"\n\n**Time left:** {hours}h {minutes}m"
                            else:
                                time_text = "\n\n&nbsp;"

                        display_name = serial.replace("Form4L-", "")
                        
                        box_text = f"**{display_name}**\n\n{status}{time_text}"
                        
                        with cols[col_idx]:
                            status_lower = status.lower()
                            if "printing" in status_lower or "preparing" in status_lower:
                                st.success(box_text, icon="🟢") 
                            elif "error" in status_lower or "failed" in status_lower:
                                st.error(box_text, icon="🔴")
                            elif "paused" in status_lower or "complete" in status_lower or "attention" in status_lower:
                                st.warning(box_text, icon="🟡")
                            elif "idle" in status_lower or "ready" in status_lower:
                                st.info(box_text, icon="🔵") 
                            else:
                                with st.container(border=True):
                                    st.write(f"⚪ {box_text}")

        time.sleep(5)

if __name__ == "__main__":
    main()