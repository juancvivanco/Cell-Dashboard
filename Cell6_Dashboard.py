import requests
import streamlit as st
import time

CLIENT_ID = st.secrets["CLIENT_ID"]
CLIENT_SECRET = st.secrets["CLIENT_SECRET"]
TARGET_PRINTERS = st.secrets["TARGET_PRINTERS"]

st.set_page_config(page_title="Cell 6 Printer Status", layout="wide")

# Hides Streamlit's default header and status bars for a clean TV dashboard look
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

def render_printer(serial, status_data, col):
    """Extracts data and draws the box in the specified layout column"""
    printer = next((p for p in status_data if p.get("serial") == serial), None)
    
    status = "Desconectada"
    time_ms = None
    resin_pct = 0
    bar_color = "#4b4b4b" 
    
    if printer:
        p_status = printer.get("printer_status", {})
        raw_status = p_status.get("status", "Desconectada").upper()
        
        # --- CATCH BASE API STATUS BLEED-THROUGH ---
        if "DOWNLOADING" in raw_status or "PRINTING" in raw_status or "RECEIVING" in raw_status:
            status = "Imprimiendo"
        elif "UNKNOWN" in raw_status or "OFFLINE" in raw_status:
            status = "Desconectada"
        elif "IDLE" in raw_status or "READY" in raw_status:
            status = "Inactiva"
        else:
            # Fallback check just in case it passes through
            if raw_status == "OFFLINE":
                status = "Desconectada"
            else:
                status = p_status.get("status", "Desconectada")
            
        current_run = p_status.get("current_print_run") or {}
        run_status = current_run.get("status", "").upper()
        
        # --- EXPLICIT STATUS OVERRIDES (SPANISH) ---
        bp_contents = p_status.get("build_platform_contents", "")
        if bp_contents == "BUILD_PLATFORM_CONTENTS_POST_PRINT":
            status = "Impresión Terminada"
        elif run_status in ["PRINTING", "DOWNLOADING", "RECEIVING", "STARTING"]:
            status = "Imprimiendo"
        elif run_status in ["PREHEAT", "PRECOAT", "POSTCOAT", "PREPRINT"]:
            status = "Preparando"
        elif run_status == "WAITING_FOR_RESOLUTION":
            status = "Revisar Impresora"
        elif run_status in ["ABORTED", "ERROR", "FAILED"]:
            status = "Error"
        elif run_status == "OFFLINE":
            status = "Desconectada"

        time_ms = current_run.get("estimated_time_remaining_ms")
        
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
            bar_color = "#ff4b4b" if resin_pct < 31 else "#21c354"

    # --- UPDATED TIME TEXT ---
    if time_ms:
        hours = time_ms // 3600000
        minutes = (time_ms % 3600000) // 60000
        time_text = f"\n\nTiempo restante: {hours}h {minutes}m"
    else:
        # Uses a non-breaking space to keep the layout height identical
        time_text = "\n\n&nbsp;"
        
    resin_html = f"""
    <div style="margin-top: -10px; margin-bottom: 5px; padding: 0 5px;">
        <span style="font-size: 0.8rem; font-weight: 600; color: #a0aab5;">Resina: {resin_pct}%</span>
        <div style="width: 100%; background-color: rgba(255,255,255,0.1); border-radius: 4px; height: 6px; margin-top: 4px;">
            <div style="width: {resin_pct}%; height: 100%; background-color: {bar_color}; border-radius: 4px;"></div>
        </div>
    </div>
    """

    display_name = serial.replace("Form4L-", "")
    box_text = f"**{display_name}**\n\n{status}{time_text}"
    
    # --- STRICT COLOR MAPPING (SPANISH) ---
    with col:
        status_upper = status.upper()
        
        if "IMPRIMIENDO" in status_upper or "PREPARANDO" in status_upper:
            st.success(box_text, icon="🟢") 
        elif "ERROR" in status_upper or "REVISAR" in status_upper:
            st.error(box_text, icon="🔴")
        elif "TERMINADA" in status_upper or "PAUSADA" in status_upper:
            st.warning(box_text, icon="🟡")
        elif "INACTIVA" in status_upper or "LISTA" in status_upper:
            st.info(box_text, icon="🔵") 
        else:
            with st.container(border=True):
                st.write(f"⚪ {box_text}")

        st.markdown(resin_html, unsafe_allow_html=True)

def main():
    st.title("Celda 6")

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

        try:
            status_data = request_all_printers_status(access_token)
        except requests.exceptions.ConnectionError:
            status_data = []
        except Exception as e:
            status_data = []
        
        with dashboard_placeholder.container():
            
            # --- ROW 1 (0 1 1 1 1 1 1 1 1 0) ---
            # 8 Printers in the back middle, empty spaces on the corners
            row1 = st.columns(10)
            with row1[0]: st.write(" ") # Empty corner
            if len(TARGET_PRINTERS) > 2: render_printer(TARGET_PRINTERS[2], status_data, row1[1]) 
            if len(TARGET_PRINTERS) > 3: render_printer(TARGET_PRINTERS[3], status_data, row1[2]) 
            if len(TARGET_PRINTERS) > 4: render_printer(TARGET_PRINTERS[4], status_data, row1[3]) 
            if len(TARGET_PRINTERS) > 5: render_printer(TARGET_PRINTERS[5], status_data, row1[4]) 
            if len(TARGET_PRINTERS) > 6: render_printer(TARGET_PRINTERS[6], status_data, row1[5]) 
            if len(TARGET_PRINTERS) > 7: render_printer(TARGET_PRINTERS[7], status_data, row1[6]) 
            if len(TARGET_PRINTERS) > 8: render_printer(TARGET_PRINTERS[8], status_data, row1[7]) 
            if len(TARGET_PRINTERS) > 9: render_printer(TARGET_PRINTERS[9], status_data, row1[8]) 
            with row1[9]: st.write(" ") # Empty corner

            st.write("") # Vertical gap

            # --- ROW 2 (1 0 0 0 0 0 0 0 0 1) ---
            # 1 Printer on left, 1 on right, open operator floor space in the middle
            row2 = st.columns(10)
            if len(TARGET_PRINTERS) > 0: render_printer(TARGET_PRINTERS[0], status_data, row2[0]) 
            for i in range(1, 9):
                with row2[i]: st.write(" ") # Empty floor space
            if len(TARGET_PRINTERS) > 10: render_printer(TARGET_PRINTERS[10], status_data, row2[9]) 

            st.write("") # Vertical gap

            # --- ROW 3 (1 0 0 0 0 0 0 0 0 1) ---
            # 1 Printer on left, 1 on right, open operator floor space in the middle
            row3 = st.columns(10)
            if len(TARGET_PRINTERS) > 1: render_printer(TARGET_PRINTERS[1], status_data, row3[0]) 
            for i in range(1, 9):
                with row3[i]: st.write(" ") # Empty floor space
            if len(TARGET_PRINTERS) > 11: render_printer(TARGET_PRINTERS[11], status_data, row3[9]) 

        # Refresh every 5 seconds
        time.sleep(5)

if __name__ == "__main__":
    main()