#!/bin/bash

cd "$(dirname "$0")"

echo "Starting Formlabs Dashboard..."
echo "Checking for required packages..."

pip3 install -r requirements.txt -q

echo "Launching Dashboard in your browser..."
python3 -m streamlit run dashboard.py