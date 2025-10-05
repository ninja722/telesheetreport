from flask import Flask, render_template, request, redirect, flash, session, send_file
import os, tempfile, threading, datetime
from telegram_report import start_monitor, validate_google_sheet, generate_pdf_for_sheet
from apscheduler.schedulers.background import BackgroundScheduler

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-me")

# Keep track of running monitors (in-memory for simple MVP)
running_monitors = {}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/connect', methods=['POST'])
def connect():
    telegram_token = request.form['telegram_token'].strip()
    sheet_url = request.form['sheet_url'].strip()
    openai_key = request.form.get('openai_key', '').strip()
    file = request.files.get('service_json')
    if not file:
        flash('Please upload service account JSON file.')
        return redirect('/')

    # Save uploaded JSON key temporarily (per-connection file)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.json')
    file.save(tmp.name)

    ok, msg = validate_google_sheet(tmp.name, sheet_url)
    if not ok:
        flash('Google Sheet validation failed: ' + msg)
        try:
            os.remove(tmp.name)
        except:
            pass
        return redirect('/')

    # Start Telegram monitoring in background thread
    monitor_id = str(len(running_monitors) + 1)
    thread = threading.Thread(
        target=start_monitor,
        args=(telegram_token, tmp.name, sheet_url, openai_key),
        daemon=True
    )
    thread.start()
    running_monitors[monitor_id] = {
        'thread': thread,
        'sheet_url': sheet_url,
        'json_path': tmp.name,
        'started': datetime.datetime.utcnow().isoformat()
    }
    flash('Connected and monitoring started. Monitor ID: ' + monitor_id)
    return redirect('/dashboard')

@app.route('/dashboard')
def dashboard():
    # show active monitors
    monitors = {k: {kk: vv for kk,vv in v.items() if kk != 'thread'} for k,v in running_monitors.items()}
    return render_template('dashboard.html', monitors=monitors)

@app.route('/generate_pdf/<monitor_id>')
def generate_pdf(monitor_id):
    info = running_monitors.get(monitor_id)
    if not info:
        flash('Monitor not found.')
        return redirect('/dashboard')
    try:
        pdf_path = generate_pdf_for_sheet(info['json_path'], info['sheet_url'])
        return send_file(pdf_path, as_attachment=True)
    except Exception as e:
        flash('Error generating PDF: ' + str(e))
        return redirect('/dashboard')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
