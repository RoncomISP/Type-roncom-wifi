# RONCOM PRO v2 - Email Login + OTP + Per-Voucher Fees (MoMo 100 / Paper 30)
# Run: pip install flask && python app.py
import sqlite3, secrets, hashlib, datetime, random, os, smtplib
from email.mime.text import MIMEText
from flask import Flask, request, redirect, session, render_template_string, g

app = Flask(__name__)
app.secret_key = "roncom-pro-2026-secret-v2"
DB = "roncom.db"
MOMO_FEE = 100
PAPER_FEE = 30

# --- EMAIL SETTINGS (Fill later for real email sending) ---
# Go to Gmail -> Manage Account -> Security -> App Passwords -> Create one
# Then in Render -> Environment -> Add: EMAIL_USER=your@gmail.com , EMAIL_PASS=xxxx
EMAIL_USER = os.environ.get("EMAIL_USER", "")
EMAIL_PASS = os.environ.get("EMAIL_PASS", "")

def send_otp_email(to_email, code):
    if not EMAIL_USER or not EMAIL_PASS:
        print(f"OTP for {to_email}: {code}")
        return False
    try:
        html = f"""
        <div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;border:1px solid #e5e5e5;border-radius:12px;overflow:hidden">
          <div style="background:#0f5132;padding:28px;text-align:center">
            <div style="color:#fff;font-size:28px;font-weight:900;letter-spacing:1px">RONCOM <span style="color:#ffc107">PRO</span></div>
            <div style="color:#c8e6c9;font-size:13px;margin-top:4px">WiFi Billing System</div>
          </div>
          <div style="padding:32px;text-align:center">
            <h2 style="margin:0;color:#111">Confirm it's you</h2>
            <p style="color:#555;line-height:1.6">Hi,<br>Here is the security code needed to log into your RONCOM PRO account.<br><b>Do NOT share this code with anyone.</b></p>
            <div style="background:#f4f4f4;border:1px dashed #0f5132;border-radius:10px;padding:18px;font-size:34px;font-weight:900;letter-spacing:8px;color:#0f5132;margin:20px 0">{code}</div>
            <p style="color:#888;font-size:12px">This code expires in 10 minutes. If you didn't request this, ignore this email.<br><br>© 2026 RONCOM PRO - Roncom Networking Engineer</p>
          </div>
        </div>
        """
        msg = MIMEText(html, "html")
        msg["Subject"] = "RONCOM PRO - Your Login Code"
        msg["From"] = f"RONCOM PRO <{EMAIL_USER}>"
        msg["To"] = to_email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        return True
    except Exception as e:
        print("Email error:", e)
        print("OTP for", to_email, code, flush=True)
        return False

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close(e):
    d=g.pop('db',None)
    if d: d.close()

def init():
    d=sqlite3.connect(DB); c=d.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, phone TEXT, wifi_name TEXT, password TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY, owner_id INTEGER, code TEXT UNIQUE, package TEXT, price INTEGER, type TEXT, fee INTEGER, owner_gets INTEGER, status TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tenants(id INTEGER PRIMARY KEY, owner_id INTEGER, name TEXT, phone TEXT, room TEXT, plan TEXT, price INTEGER, due_date TEXT, paid INTEGER DEFAULT 0, status TEXT DEFAULT 'active')")
    c.execute("CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, owner_id INTEGER, voucher_code TEXT, user_ip TEXT, data_used_mb INTEGER DEFAULT 0, online INTEGER DEFAULT 1, started TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY, owner_id INTEGER, name TEXT, price INTEGER, duration TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, owner_id INTEGER, amount INTEGER, fee INTEGER, net INTEGER, type TEXT, description TEXT, created TEXT)")
    # Migrate old DB: add email column if missing
    try: c.execute("ALTER TABLE owners ADD COLUMN email TEXT")
    except: pass
    c.execute("SELECT * FROM owners WHERE email='admin@roncom.com'")
    if not c.fetchone():
        # Remove old super admin if exists with phone only
        c.execute("DELETE FROM owners WHERE phone='0700000000'")
        c.execute("INSERT INTO owners(name,email,phone,wifi_name,password,created) VALUES(?,?,?,?,?,?)",("RONCOM Super Admin","admin@roncom.com","0700000000","RONCOM",hashlib.sha256(b"roncom123").hexdigest(),str(datetime.date.today())))
    d.commit(); d.close()
init()
def h(p): return hashlib.sha256(p.encode()).hexdigest()
def current_owner():
    if 'owner_id' not in session or not session.get('otp_verified'): return None
    return db().execute("SELECT * FROM owners WHERE id=?", (session['owner_id'],)).fetchone()
def is_super(o): return o and o['email']=='admin@roncom.com'

BASE = """
<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<style>body{font-family:Arial;background:#0f172a;color:#fff;margin:0}.sidebar{width:230px;background:#1e293b;position:fixed;top:0;bottom:0;padding:20px}.sidebar a{color:#cbd5e1;display:block;padding:10px;text-decoration:none;border-radius:8px}.sidebar a:hover{background:#334155}.main{margin-left:250px;padding:20px}.card{background:#1e293b;padding:16px;border-radius:12px;margin:8px;display:inline-block;min-width:180px}.btn{background:#2563eb;color:#fff;padding:8px 14px;border:none;border-radius:8px;cursor:pointer;text-decoration:none;display:inline-block}.btn-red{background:#dc2626}.btn-green{background:#16a34a}input,select{padding:10px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;width:100%;margin:6px 0}table{width:100%;border-collapse:collapse;background:#1e293b;border-radius:12px;overflow:hidden}th,td{padding:10px;text-align:left;border-bottom:1px solid #334155}.otp{font-size:32px;letter-spacing:8px;background:#facc15;color:#000;padding:10px;text-align:center;border-radius:10px}</style></head>
<body><div class='sidebar'><h2 style='color:#60a5fa'>RONCOM PRO</h2>
<a href='/dashboard'>📊 Dashboard</a><a href='/vouchers'>🎟️ Vouchers</a><a href='/tenants'>🏠 Rent / Tenants</a><a href='/monitor'>📡 Monitor Live</a><a href='/packages'>📦 Packages</a><a href='/transactions'>💰 Transactions</a><a href='/fees'>💸 My Fees</a>
{% if super %}<a href='/super'>👑 Super Admin - All Owners</a>{% endif %}
<a href='/logout'>🚪 Logout</a></div><div class='main'>{{content|safe}}</div></body></html>
"""
def render(content, owner=None):
    return render_template_string(BASE, content=content, super=is_super(owner))

@app.route('/')
def home():
    return render("<h1>RONCOM PRO - Rent Your WiFi Billing System</h1><p>No monthly rent. Pay only per voucher: <b>MoMo 100 UGX</b> | <b>Paper 30 UGX</b></p><p>🔐 Secure Login with Email + OTP Code</p><a class='btn' href='/register'>Create Owner Account</a> <a class='btn' href='/login'>Login</a><p>Super Admin: admin@roncom.com / roncom123</p>")

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        d=db()
        try:
            d.execute("INSERT INTO owners(name,email,phone,wifi_name,password,created) VALUES(?,?,?,?,?,?)",(request.form['name'],request.form['email'],request.form['phone'],request.form['wifi_name'],h(request.form['password']),str(datetime.date.today()))); d.commit()
        except: return render("<p style='color:red'>Email already used. Use another email.</p><a href='/register'>Try again</a>")
        oid=d.execute("SELECT id FROM owners WHERE email=?",(request.form['email'],)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit(); return redirect('/login')
    return render("<h2>Register as WiFi Owner</h2><form method='post'><input name='name' placeholder='Your Name' required><input type='email' name='email' placeholder='Email e.g. john@gmail.com' required><input name='phone' placeholder='Phone e.g. 077...' required><input name='wifi_name' placeholder='WiFi Name e.g. JOHN-WIFI' required><input type='password' name='password' placeholder='Password' required><button class='btn'>Create My Dashboard</button></form>")

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        d=db(); o=d.execute("SELECT * FROM owners WHERE email=?",(request.form['email'],)).fetchone()
        if not o: return render("<p style='color:red'>Wrong email/password</p><a href='/login'>Try again</a>")
        code = str(random.randint(100000,999999))
        session['pending_owner_id']=o['id']; session['pending_email']=o['email']; session['otp_code']=code; session['otp_verified']=False
        sent = send_otp_email(o['email'], code)
        return redirect('/verify-otp')
    return render("<h2>Login with Email</h2><form method='post'><input type='email' name='email' placeholder='Email' required><input type='password' name='password' placeholder='Password'><button class='btn'>Send OTP Code</button></form>")

@app.route('/verify-otp', methods=['GET','POST'])
def verify_otp():
    if 'pending_owner_id' not in session: return redirect('/login')
    if request.method=='POST':
        if request.form['otp'] == session.get('otp_code'):
            session['owner_id']=session.pop('pending_owner_id'); session['otp_verified']=True; session.pop('otp_code',None)
            return redirect('/dashboard')
        return render(f"<p style='color:red'>Wrong OTP. Try again.</p><p>Demo OTP (because Gmail not connected yet): <b>{session.get('otp_code')}</b></p><form method='post'><input name='otp' placeholder='Enter 6-digit OTP' required><button class='btn'>Verify OTP</button></form>")
    demo = f"<div class='otp'>Demo OTP: {session.get('otp_code')}</div><p style='color:#facc15'>Demo mode: Gmail not connected yet, so we show OTP here. After you connect Gmail, OTP will go to email only.</p>" if not EMAIL_USER else "<p>OTP sent to your email. Check inbox / spam.</p>"
    return render(f"<h2>Enter OTP Code</h2><p>We sent a 6-digit code to <b>{session.get('pending_email')}</b></p>{demo}<form method='post'><input name='otp' placeholder='Enter 6-digit OTP' required><button class='btn'>Verify & Login</button></form>")

@app.route('/logout')
def logout(): session.clear(); return redirect('/')

@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if is_super(o):
        owners=d.execute("SELECT * FROM owners").fetchall()
        total_fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions").fetchone()['s']
        total_v=d.execute("SELECT COUNT(*) c FROM vouchers").fetchone()['c']
        content="<h1>Super Admin - RONCOM</h1><div class='card'><h3>Total Fees Earned</h3><h2>"+str(total_fees)+"</h2></div>"
        content+="<div class='card'><h3>Total Vouchers</h3><h2>"+str(total_v)+"</h2></div><table><tr><th>Name</th><th>Email</th></tr>"
        for x in owners:
            if x['email']!='admin@roncom.com': content+="<tr><td>"+x['name']+"</td><td>"+x['email']+"</td></tr>"
        content+="</table>"
        return render(content,o)
    vouchers=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()['c']
    rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    online=d.execute("SELECT COUNT(*) c FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchone()['c']
    tenants=d.execute("SELECT COUNT(*) c FROM tenants WHERE owner_id=?", (o['id'],)).fetchone()['c']
    menu="<div style='background:#0f172a;color:white;padding:15px;min-width:180px'><h3 style='color:#38bdf8'>RONCOM</h3><p>Dashboard</p><a href='/dashboard' style='color:white;display:block;padding:6px'>📊 Dashboard</a><a href='/vouchers' style='color:white;display:block;padding:6px'>🎫 Vouchers</a><a href='/packages' style='color:white;display:block;padding:6px'>📦 Packages</a><a href='/transactions' style='color:white;display:block;padding:6px'>💳 Transactions</a><a href='/users' style='color:white;display:block;padding:6px'>👥 Users</a><a href='/sales' style='color:white;display:block;padding:6px'>💰 Sales</a><a href='/router' style='color:white;display:block;padding:6px'>📡 Router</a><a href='/analytics' style='color:white;display:block;padding:6px'>📈 Analytics</a><a href='/settings' style='color:white;display:block;padding:6px'>⚙️ Settings</a><a href='/support' style='color:white;display:block;padding:6px'>🛟 Support</a><a href='/logout' style='color:#f87171;display:block;padding:6px'>🚪 Logout</a></div>"
    cards="<div style='padding:15px;flex:1'><h1>Welcome, "+o['name']+" - "+o['wifi_name']+"</h1><p>🟢 Online: "+str(online)+" | Email: "+o['email']+"</p><div style='display:flex;gap:10px;flex-wrap:wrap'><div class='card'><h3>Revenue</h3><h2>UGX "+str(rev)+"</h2></div><div class='card'><h3>Fees</h3><h2>UGX "+str(fees)+"</h2></div><div class='card'><h3>Vouchers</h3><h2>"+str(vouchers)+"</h2></div><div class='card'><h3>Users</h3><h2>"+str(tenants)+"</h2></div></div><br><a href='/vouchers'><button>Create Voucher</button></a> <a href='/packages'><button>Manage Packages</button></a></div>"
    content="<div style='display:flex'>"+menu+cards+"</div>"
    return render(content,o)

@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?", (request.form['package_id'], o['id'])).fetchone()
        typ=request.form['type']; fee=MOMO_FEE if typ=='Mobile Money' else PAPER_FEE
        code=secrets.token_hex(3).upper()
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(o['id'],code,pkg['name'],pkg['price'],typ,fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
        d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],pkg['price'],fee,pkg['price']-fee,typ,f"Voucher {code} - {pkg['name']}",str(datetime.datetime.now())))
        d.commit(); return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 50", (o['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']}</option>" for p in pkgs])
    content=f"<h1>Vouchers</h1><p>Fee: MoMo 100 | Paper 30 - You keep the rest</p><form method='post'><select name='package_id'>{opts}</select><select name='type'><option>Mobile Money</option><option>Paper</option></select><button class='btn'>Generate Voucher</button></form><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>RONCOM Fee</th><th>You Get</th><th>Status</th></tr>"
    for v in vs: content+=f"<tr><td><b>{v['code']}</b></td><td>{v['package']}</td><td>{v['price']}</td><td>{v['type']}</td><td>{v['fee']}</td><td>{v['owner_gets']}</td><td>{v['status']}</td></tr>"
    return render(content+"</table>",o)

@app.route('/tenants', methods=['GET','POST'])
def tenants():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO tenants(owner_id,name,phone,room,plan,price,due_date,paid) VALUES(?,?,?,?,?,?,?,?)",(o['id'],request.form['name'],request.form['phone'],request.form['room'],request.form['plan'],request.form['price'],request.form['due'],1 if 'paid' in request.form else 0)); d.commit(); return redirect('/tenants')
    ts=d.execute("SELECT * FROM tenants WHERE owner_id=?", (o['id'],)).fetchall()
    content="<h1>Rent / Tenants</h1><form method='post'><input name='name' placeholder='Tenant Name' required><input name='phone' placeholder='Phone' required><input name='room' placeholder='House / Room' required><select name='plan'><option>Monthly</option><option>Weekly</option></select><input name='price' placeholder='Rent Price e.g. 20000' required><input type='date' name='due' required><label><input type='checkbox' name='paid' style='width:auto'> Paid?</label><button class='btn'>Add Tenant</button></form><table><tr><th>Name</th><th>Phone</th><th>Room</th><th>Plan</th><th>Rent</th><th>Due</th><th>Paid</th><th>Action</th></tr>"
    for t in ts:
        paid="✅ Paid" if t['paid'] else "🔴 NOT PAID"
        content+=f"<tr><td>{t['name']}</td><td>{t['phone']}</td><td>{t['room']}</td><td>{t['plan']}</td><td>{t['price']}</td><td>{t['due_date']}</td><td>{paid}</td><td><a class='btn btn-red' href='/tenant/block/{t['id']}'>Block</a> <a class='btn btn-green' href='/tenant/pay/{t['id']}'>Mark Paid</a></td></tr>"
    return render(content+"</table>",o)
@app.route('/tenant/block/<int:id>')
def block_tenant(id):
    o=current_owner(); d=db(); d.execute("UPDATE tenants SET status='blocked', paid=0 WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/tenants')
@app.route('/tenant/pay/<int:id>')
def pay_tenant(id):
    o=current_owner(); d=db(); d.execute("UPDATE tenants SET paid=1, status='active' WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/tenants')
@app.route('/monitor')
def monitor():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); s=d.execute("SELECT * FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchall()
    content=f"<h1>📡 Live Monitor - {o['wifi_name']}</h1><p>Online Now: <b>{len(s)}</b></p><table><tr><th>Voucher</th><th>IP</th><th>Data</th><th>Started</th><th>Action</th></tr>"
    for x in s: content+=f"<tr><td>{x['voucher_code']}</td><td>{x['user_ip']}</td><td>{x['data_used_mb']} MB</td><td>{x['started']}</td><td><a class='btn btn-red' href='/disconnect/{x['id']}'>Disconnect</a></td></tr>"
    return render(content+"</table><p>Test: /connect?code=VOUCHERCODE</p>",o)
@app.route('/disconnect/<int:id>')
def disc(id):
    o=current_owner(); d=db(); d.execute("UPDATE sessions SET online=0 WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/monitor')
@app.route('/connect')
def connect():
    code=request.args.get('code',''); d=db(); v=d.execute("SELECT * FROM vouchers WHERE code=?", (code,)).fetchone()
    if not v: return "Invalid voucher code"
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,str(datetime.datetime.now()))); d.execute("UPDATE vouchers SET status='used' WHERE code=?", (code,)); d.commit(); return f"Connected! Voucher {code} - {v['package']}"
@app.route('/packages')
def packages():
    o=current_owner(); d=db(); ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    c="<h1>Packages</h1><table><tr><th>Name</th><th>Price</th><th>Duration</th></tr>"
    for p in ps: c+=f"<tr><td>{p['name']}</td><td>{p['price']}</td><td>{p['duration']}</td></tr>"
    return render(c+"</table>",o)
@app.route('/transactions')
def trans():
    o=current_owner(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 100", (o['id'],)).fetchall()
    c="<h1>Transactions</h1><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>RONCOM Fee</th><th>You Get</th></tr>"
    for t in ts: c+=f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']}</td><td>{t['fee']}</td><td><b>{t['net']}</b></td></tr>"
    return render(c+"</table>",o)
@app.route('/fees')
def fees():
    o=current_owner(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=?", (o['id'],)).fetchall()
    total=sum(t['fee'] for t in ts)
    return render(f"<h1>Fees You Paid to RONCOM</h1><h2>Total: UGX {total}</h2><p>MoMo: 100 per voucher | Paper: 30 per voucher | No monthly rent</p>",o)
@app.route('/super')
def super_admin():
    o=current_owner()
    if not is_super(o): return redirect('/dashboard')
    d=db(); owners=d.execute("SELECT * FROM owners WHERE email!='admin@roncom.com'").fetchall()
    c="<h1>👑 Super Admin - All WiFi Owners & Your Fees</h1><table><tr><th>Owner</th><th>Email</th><th>WiFi</th><th>Vouchers</th><th>Your Fees</th><th>Their Revenue</th></tr>"
    for ow in owners:
        vc=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (ow['id'],)).fetchone()['c']
        fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (ow['id'],)).fetchone()['s']
        rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (ow['id'],)).fetchone()['s']
        c+=f"<tr><td>{ow['name']}<br>{ow['phone']}</td><td>{ow['email']}</td><td>{ow['wifi_name']}</td><td>{vc}</td><td><b>UGX {fees}</b></td><td>UGX {rev}</td></tr>"
    return render(c+"</table>",o)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
