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

    # --- THIS IS THE INITIAL SETUP BLOCK YOU NAILED ---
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

        try:
            status_data = request_all_printers_status(access_token)
        except requests.exceptions.ConnectionError:
            status_data = []
        except Exception as e:
            status_data = []
        
        with dashboard_placeholder.container():
            
            for row in range(3):
                cols = st.columns(4)
                
                for col_idx in range(4):
                    printer_index = (row * 4) + col_idx
                    
                    if printer_index < len(TARGET_PRINTERS):
                        serial = TARGET_PRINTERS[printer_index]
                        
                        printer = next((p for p in status_data if p.get("serial") == serial), None)
                        
                        status = "Offline"
                        time_text = ""
                        resin_html = "" # Default to empty if no data is found
                        
                        if printer:
                            p_status = printer.get("printer_status", {})
                            status = p_status.get("status", "Offline")
                            
                            # Catch the literal "UNKNOWN" connection loss text
                            if status.upper() == "UNKNOWN":
                                status = "Offline"
                                
                            current_run = p_status.get("current_print_run") or {}
                            run_status = current_run.get("status", "").upper()
                            
                            # Check if print is still on BP
                            bp_contents = p_status.get("build_platform_contents", "")
                            if bp_contents == "BUILD_PLATFORM_CONTENTS_POST_PRINT":
                                status = "Print Complete"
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

                            cartridges = printer.get("cartridge_status") or []
                            total_initial = 0
                            total_dispensed = 0
                            
                            for c_status in cartridges:
                                if c_status: 
                                    cart_info = c_status.get("cartridge")
                                    if cart_info: 
                                        total_initial += cart_info.get("initial_volume_ml", 0)
                                        total_dispensed += cart_info.get("volume_dispensed_ml", 0)
                                        
                            if total_initial > 0:
                                remaining = total_initial - total_dispensed
                                resin_pct = max(0, min(100, int((remaining / total_initial) * 100)))
                                bar_color = "#ff4b4b" if resin_pct < 30 else "#21c354"
                                
                                resin_html = f"""
                                <div style="margin-top: -10px; margin-bottom: 15px; padding: 0 5px;">
                                    <span style="font-size: 0.8rem; font-weight: 600; color: #a0aab5;">Resin level: {resin_pct}%</span>
                                    <div style="width: 100%; background-color: rgba(255,255,255,0.1); border-radius: 4px; height: 6px; margin-top: 4px;">
                                        <div style="width: {resin_pct}%; height: 100%; background-color: {bar_color}; border-radius: 4px;"></div>
                                    </div>
                                </div>
                                """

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

                            if resin_html:
                                st.markdown(resin_html, unsafe_allow_html=True)

        time.sleep(5)

if __name__ == "__main__":
    main()