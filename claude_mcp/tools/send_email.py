"""
Sends .tmp/report.html to adil70722156@gmail.com via Resend API.

Setup:
    Add RESEND_API_KEY to .env

Usage:
    python tools/send_email.py
"""

import os
import sys
from datetime import date
from pathlib import Path

import resend
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

REPORT_PATH = Path(__file__).parent.parent / ".tmp" / "report.html"
RECIPIENT = "adil70722156@gmail.com"
SENDER = "AI Report <onboarding@resend.dev>"


def main():
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        print("Error: RESEND_API_KEY not set in .env")
        sys.exit(1)

    if not REPORT_PATH.exists():
        print(f"Error: {REPORT_PATH} not found. Run generate_report.py first.")
        sys.exit(1)

    resend.api_key = api_key
    html = REPORT_PATH.read_text(encoding="utf-8")
    report_date = date.today().isoformat()

    result = resend.Emails.send({
        "from": SENDER,
        "to": [RECIPIENT],
        "subject": f"AI Model Report — {report_date}",
        "html": html,
    })

    print(f"Email sent — ID: {result['id']}")


if __name__ == "__main__":
    main()
