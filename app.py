from flask import Flask, request, render_template_string, redirect
import sqlite3
import random
import string
import datetime

app = Flask(__name__)
PAY_NUMBER = "0200930033"  # Your MoMo number


def init_db():
    conn = sqlite3.connect('roncom.db')
    conn.execute('CREATE TABLE IF NOT EXISTS vouchers (code TEXT, plan TEXT, price INTEGER, status TEXT, created TEXT, expiry TEXT, phone TEXT, txid TEXT)')
    # Auto-fix old database: add txid column if missing
    try:
        conn.execute('ALTER TABLE vouchers ADD COLUMN txid TEXT')
    except:
        pass
    conn.execute('CREATE TABLE IF NOT EXISTS logins (code TEXT, time TEXT)')
    conn.commit()
    conn.close()


init_db()

PLANS = {"3Hrs": (500, 3), "Daily": (1500, 24), "3 Days": (
    3000, 72), "Weekly": (6000, 168), "Monthly": (20000, 720)}

LOGIN_PAGE = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RONCOM WiFi</title>
<style>
*{box-sizing:border-box}
body{font-family:Arial;background:#000;margin:0;padding:15px}
.card{background:#0A0A0A;max-width:400px;margin:auto;border-radius:20px;padding:22px;border:1px solid #222;box-shadow:0 0 30px rgba(255,0,0,0.25)}
.logo{text-align:center;font-size:54px;font-weight:900;font-family:'Arial Black',Arial,sans-serif;letter-spacing:-2px;margin:0}
.logo .r{color:#FF0000;text-shadow:0 0 25px rgba(255,0,0,0.7)}.logo .c{color:#FFF}
.wifi{text-align:center;color:#FF0000;font-size:30px;margin:2px 0}
.sub{text-align:center;color:#A1A1AA;font-size:13px}
.top{display:flex;gap:8px;margin-top:15px}
.top input{flex:1;padding:14px;border:1px solid #333;border-radius:10px;background:#111;color:white}
.top button{background:#FF0000;color:white;border:0;padding:14px 20px;border-radius:10px;font-weight:900}
.find{display:block;text-align:center;background:#111;color:#fff;padding:10px;border-radius:20px;font-size:12px;margin:12px 0;text-decoration:none;border:1px solid #333}
.title{text-align:center;font-size:12px;color:#A1A1AA;margin:12px 0}
.pkg{display:flex;align-items:center;justify-content:space-between;background:#111;padding:14px;border-radius:12px;margin-bottom:8px;border:1px solid #222}
.pkg b{font-size:14px;color:white}.pkg small{color:#A1A1AA}.price{color:#FF0000;font-weight:900}
.buy{background:#FF0000;color:white;border:0;padding:9px 20px;border-radius:20px;font-weight:900;text-decoration:none;font-size:13px}
.accept{background:#111;padding:13px;border-radius:12px;text-align:center;font-size:12px;margin-top:10px;color:white;border:1px solid #222}
.accept b{color:#FF0000}.accept span{color:#FFCC00;font-weight:bold}
.support{text-align:center;font-size:11px;color:#A1A1AA;margin-top:12px}.support b{color:#FF0000;font-size:15px}
</style></head><body>
<div class="card">
<p class="logo"><span class="r">RON</span><span class="c">com</span></p><p class="wifi">📶</p><p class="sub">Enjoy Unlimited Internet WI-FI</p>
<form method="POST" action="/connect" class="top"><input name="code" placeholder="Enter your voucher code" required><button>Login</button></form>
<a class="find" href="/find">🔍 Already bought? Find My Voucher</a>
<p class="title">Select a package and pay with Mobile Money</p>
<div class="pkg"><div><b>3Hrs</b><br><small>3 Hours</small></div><div class="price">UGX 500</div><a class="buy" href="/buy?plan=3Hrs">BUY</a></div>
<div class="pkg"><div><b>Daily</b><br><small>1 Day</small></div><div class="price">UGX 1,500</div><a class="buy" href="/buy?plan=Daily">BUY</a></div>
<div class="pkg"><div><b>3 Days</b><br><small>3 Days</small></div><div class="price">UGX 3,000</div><a class="buy" href="/buy?plan=3 Days">BUY</a></div>
<div class="pkg"><div><b>Weekly</b><br><small>1 Week</small></div><div class="price">UGX 6,000</div><a class="buy" href="/buy?plan=Weekly">BUY</a></div>
<div class="pkg"><div><b>Monthly</b><br><small>30 Days</small></div><div class="price">UGX 20,000</div><a class="buy" href="/buy?plan=Monthly">BUY</a></div>
<div class="accept">We accept:<br><b>airtel</b> Money &nbsp; <span>MoMo</span> MTN</div>
<p class="support">Need help? Contact support:<br><b>0200930033</b></p></div></body></html>
"""


def page(title, body):
    return f"""<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{{font-family:Arial;background:#000;color:white;padding:20px;text-align:center}}
.card{{background:#0A0A0A;max-width:400px;margin:auto;padding:22px;border-radius:20px;border:1px solid #222}}
input{{width:95%;padding:14px;border-radius:10px;border:1px solid #333;background:#111;color:white;margin:10px 0}}
button{{background:#FF0000;color:white;border:0;padding:14px;width:100%;border-radius:10px;font-weight:900}}
a{{color:#FF0000}} .paybox{{background:#111;padding:15px;border-radius:12px;border:1px dashed #FF0000}}
.code{{font-size:28px;color:#FF0000;font-weight:900;background:#111;padding:15px;border-radius:12px;letter-spacing:2px}}
.vbox{{background:#111;padding:14px;border-radius:12px;margin:8px 0;border:1px solid #333;text-align:left}}
</style></head><body><div class="card"><h1 style="color:#FF0000">RON<span style="color:white">com</span></h1><h2>{title}</h2>{body}<br><a href="/">← Back to Login</a></div></body></html>"""


@app.route('/')
def home(): return render_template_string(LOGIN_PAGE)


@app.route('/buy')
def buy():
    plan = request.args.get('plan', 'Daily')
    price = PLANS.get(plan, (1500, 24))[0]
    body = f"""<p style="color:#aaa">You selected <b>{plan} - UGX {price:,}</b></p>
    <div class="paybox"><b>STEP 1: Send Money</b><br><br>Send <b style="color:#FF0000">UGX {price:,}</b> to<br><b style="font-size:24px"> {PAY_NUMBER} </b><br><small>RONCOM - MTN MoMo / Airtel Money</small><br><br>Use your phone: *165# or *185#</div><br>
    <form method="POST" action="/buy_confirm"><input type="hidden" name="plan" value="{plan}">
    <b>STEP 2: Enter Details</b><br>
    <input name="phone" placeholder="Your phone e.g 0771234567" required>
    <input name="txid" placeholder="MoMo Transaction ID e.g 1234567890" required>
    <button>I HAVE PAID → GET CODE</button></form><p style="color:#aaa;font-size:12px">Your code will be PENDING until we confirm payment.<br>Usually approved in 1-2 minutes.</p>"""
    return page(f"Buy {plan} - UGX {price:,}", body)


@app.route('/buy_confirm', methods=['POST'])
def buy_confirm():
    plan = request.form.get('plan')
    phone = request.form.get('phone')
    txid = request.form.get('txid')
    price, hours = PLANS.get(plan, (1500, 24))
    now = datetime.datetime.now()
    expiry = now + datetime.timedelta(hours=hours)
    code = 'RC-' + \
        ''.join(random.choices(string.ascii_uppercase+string.digits, k=5))
    conn = sqlite3.connect('roncom.db')
    # Check duplicate TXID
    if conn.execute("SELECT code FROM vouchers WHERE txid=?", (txid,)).fetchone():
        conn.close()
        return page("❌ Already Used", "<p>This Transaction ID was already used. Check your MoMo SMS.</p>")
    conn.execute("INSERT INTO vouchers VALUES (?,?,?,?,?,?,?,?)",
                 (code, plan, price, 'PENDING', str(now), str(expiry), phone, txid))
    conn.commit()
    conn.close()
    body = f"""<p>Plan: <b>{plan} - UGX {price:,}</b><br>Phone: {phone}<br>TXID: {txid}<br><br><span style="color:#FFCC00">⏳ WAITING FOR APPROVAL</span><br><small>We are checking your payment. Check Find My Voucher in 1-2 mins.</small></p><div class="code">{code}</div><p style="color:#aaa">Save this code! You will use it to login after approval.</p>"""
    return page("✅ Request Received!", body)


@app.route('/find', methods=['GET', 'POST'])
def find():
    if request.method == 'GET':
        body = """<p style="color:#aaa">Enter phone you used to buy</p><form method="POST" action="/find"><input name="phone" placeholder="e.g 0771234567" required><button>FIND MY CODES</button></form>"""
        return page("🔍 Find My Voucher", body)
    phone = request.form.get('phone', '').strip()
    conn = sqlite3.connect('roncom.db')
    rows = conn.execute(
        "SELECT code, plan, price, status, expiry, txid FROM vouchers WHERE phone=? ORDER BY rowid DESC", (phone,)).fetchall()
    conn.close()
    if not rows:
        body = f"<p style='color:#FF0000'>No vouchers for {phone}</p><form method='POST' action='/find'><input name='phone' placeholder='e.g 0771234567' required><button>FIND AGAIN</button></form>"
    else:
        body = ""
        for r in rows:
            color = "#22C55E" if r[3] == "ACTIVE" else (
                "#FFCC00" if r[3] == "PENDING" else "#FF0000")
            note = "<br><small style='color:#FFCC00'>⏳ Waiting for approval - Check again in 1 min</small>" if r[
                3] == "PENDING" else ""
            body += f"<div class='vbox'><div style='color:#FF0000;font-weight:900;font-size:20px'>{r[0]}</div><div>{r[1]} - UGX {r[2]:,}<br>TXID: {r[5]}<br>Expires: {r[4][:16] if r[4] else '-'}<br>Status: <b style='color:{color}'>{r[3]}</b>{note}</div></div>"
        body += f"<form method='POST' action='/find'><input type='hidden' name='phone' value='{phone}'><button>REFRESH STATUS</button></form>"
    return page("🔍 Find My Voucher", body)


@app.route('/connect', methods=['POST'])
def connect():
    code = request.form.get('code', '').strip().upper()
    conn = sqlite3.connect('roncom.db')
    cur = conn.cursor()
    cur.execute(
        "SELECT plan, price, status, expiry FROM vouchers WHERE code=?", (code,))
    row = cur.fetchone()
    if not row:
        return page("❌ Invalid Code!", "That code does not exist.")
    if row[2] == 'PENDING':
        return page("⏳ Not Approved Yet!", "Your payment is still waiting for approval.<br>Check Find My Voucher in 1-2 mins or call 0200930033.")
    try:
        exp = datetime.datetime.fromisoformat(row[3])
        if datetime.datetime.now() > exp:
            cur.execute(
                "UPDATE vouchers SET status='EXPIRED' WHERE code=?", (code,))
            conn.commit()
            conn.close()
            return page("❌ Code Expired!", "Buy a new one.")
    except:
        pass
    if row[2] in ('USED', 'EXPIRED'):
        return page(f"❌ Code {row[2]}!", "Buy a new one.")
    cur.execute("UPDATE vouchers SET status='USED' WHERE code=?", (code,))
    cur.execute("INSERT INTO logins VALUES (?,?)",
                (code, str(datetime.datetime.now())))
    conn.commit()
    conn.close()
    return page("✅ CONNECTED!", f"<h3>{row[0]} Activated - You are now online!</h3><div class='code'>{code}</div><p>Expires: {row[3][:16]}</p>")


@app.route('/admin')
def admin():
    conn = sqlite3.connect('roncom.db')
    rows = conn.execute(
        "SELECT * FROM vouchers ORDER BY rowid DESC").fetchall()
    total = conn.execute(
        "SELECT SUM(price) FROM vouchers WHERE status IN ('USED','ACTIVE')").fetchone()[0] or 0
    pending = conn.execute(
        "SELECT COUNT(*) FROM vouchers WHERE status='PENDING'").fetchone()[0]
    conn.close()
    html = "<body style='font-family:Arial;background:#000;color:white;padding:15px'><h1 style='color:#FF0000'>RON<span style='color:white'>com</span> ADMIN</h1>"
    html += f"<h3>Sales: UGX {total:,} | Pending Approval: <span style='color:#FFCC00'>{pending}</span> | Total: {len(rows)}</h3><p>Check MoMo SMS on 0200930033 then APPROVE</p>"
    html += "<form method='POST' action='/generate'><select name='plan' style='padding:12px;width:100%;background:#111;color:white'>"
    for k, (v, h) in PLANS.items():
        html += f"<option value='{k}'>{k} - {v}</option>"
    html += "</select><br><br><input name='qty' type='number' value='5' style='padding:12px;width:95%;background:#111;color:white'><br><br><button style='background:#FF0000;color:white;padding:13px;width:100%;border:0;border-radius:8px;font-weight:900'>GENERATE VOUCHERS</button></form><hr>"
    html += "<table width='100%' style='font-size:12px'><tr><th>Code</th><th>Plan</th><th>Phone</th><th>TXID</th><th>Status</th><th>Action</th></tr>"
    for r in rows:
        color = '#22C55E' if r[3] == 'ACTIVE' else (
            '#FFCC00' if r[3] == 'PENDING' else '#FF0000')
        action = f"<a href='/approve/{r[0]}' style='background:#22C55E;color:white;padding:6px 10px;border-radius:6px;text-decoration:none'>APPROVE</a> <a href='/reject/{r[0]}' style='background:#FF0000;color:white;padding:6px 10px;border-radius:6px;text-decoration:none'>REJECT</a>" if r[3] == 'PENDING' else "-"
        txid = r[7] if len(r) > 7 else "-"
        html += f"<tr><td><b>{r[0]}</b></td><td>{r[1]}</td><td>{r[6] or '-'}</td><td>{txid}</td><td style='color:{color}'><b>{r[3]}</b></td><td>{action}</td></tr>"
    html += "</table></body>"
    return html


@app.route('/approve/<code>')
def approve(code):
    conn = sqlite3.connect('roncom.db')
    conn.execute("UPDATE vouchers SET status='ACTIVE' WHERE code=?", (code,))
    conn.commit()
    conn.close()
    return redirect('/admin')


@app.route('/reject/<code>')
def reject(code):
    conn = sqlite3.connect('roncom.db')
    conn.execute("UPDATE vouchers SET status='REJECTED' WHERE code=?", (code,))
    conn.commit()
    conn.close()
    return redirect('/admin')


@app.route('/generate', methods=['POST'])
def generate():
    plan = request.form.get('plan')
    qty = int(request.form.get('qty', 1))
    price, hours = PLANS.get(plan, (1500, 24))
    now = datetime.datetime.now()
    expiry = now + datetime.timedelta(hours=hours)
    conn = sqlite3.connect('roncom.db')
    for _ in range(qty):
        code = 'RC-' + \
            ''.join(random.choices(string.ascii_uppercase+string.digits, k=5))
        conn.execute("INSERT INTO vouchers VALUES (?,?,?,?,?,?,?,?)", (code,
                     plan, price, 'ACTIVE', str(now), str(expiry), 'ADMIN', 'ADMIN'))
    conn.commit()
    conn.close()
    return redirect('/admin')


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
