@echo off
echo Starting Formlabs Dashboard...
echo Checking for required packages...

pip install -r requirements.txt -q

echo Launching Dashboard in your browser...
python -m streamlit run Cell6_Dashboard.py

pause