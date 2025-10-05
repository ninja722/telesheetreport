import gspread
from oauth2client.service_account import ServiceAccountCredentials
import datetime, os
from fpdf import FPDF
from telethon import TelegramClient, events

# NOTE: Telethon normally requires api_id and api_hash for user sessions.
# For bot usage we can start with a bot token only when using the 'start(bot_token=...)' convenience.
# However some environments expect api_id/api_hash; for a simple MVP we use placeholders.

def validate_google_sheet(json_path, sheet_url):
    try:
        scope = [
            "https://spreadsheets.google.com/feeds",
            "https://www.googleapis.com/auth/drive"
        ]
        creds = ServiceAccountCredentials.from_json_keyfile_name(json_path, scope)
        client = gspread.authorize(creds)
        sheet = client.open_by_url(sheet_url).sheet1
        # Append a small connect row for verification (non-destructive)
        sheet.append_row(['telesheetreport_connected', datetime.datetime.utcnow().isoformat()])
        return True, "OK"
    except Exception as e:
        return False, str(e)

def generate_pdf_for_sheet(json_path, sheet_url):
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name(json_path, scope)
    client = gspread.authorize(creds)
    sheet = client.open_by_url(sheet_url).sheet1
    data = sheet.get_all_values()

    today = datetime.date.today().isoformat()
    out_dir = os.path.join('/tmp', 'telesheet_reports')
    os.makedirs(out_dir, exist_ok=True)
    filename = f"telesheet_report_{today}.pdf"
    path = os.path.join(out_dir, filename)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font('Arial', size=12)
    pdf.cell(0, 10, txt=f'Telegram Chat Report - {today}', ln=True, align='C')
    pdf.ln(6)
    # write header if present
    for row in data:
        line = " | ".join(row)
        # ensure line length handled
        pdf.multi_cell(0, 8, line)
    pdf.output(path)
    return path

def start_monitor(bot_token, json_path, sheet_url, openai_key=''):
    # Connect to Google Sheet
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name(json_path, scope)
    client = gspread.authorize(creds)
    sheet = client.open_by_url(sheet_url).sheet1

    # Start Telethon client for bot
    api_id = 1234567
    api_hash = '0123456789abcdef0123456789abcdef'
    client_name = f"telesheet_bot_{int(datetime.datetime.utcnow().timestamp())}"
    tg = TelegramClient(client_name, api_id, api_hash).start(bot_token=bot_token)

    @tg.on(events.NewMessage)
    async def handler(event):
        try:
            sender = await event.get_sender()
            name = sender.first_name if sender and hasattr(sender, 'first_name') else 'Unknown'
            text = event.message.message if event.message and hasattr(event.message, 'message') else ''
            ts = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
            sheet.append_row([ts, name, text])
        except Exception as e:
            # simple error handling; in production log properly
            print('Error writing message to sheet:', e)

    print('Telethon listener started (telesheetreport).')
    tg.run_until_disconnected()
