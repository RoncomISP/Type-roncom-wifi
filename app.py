# RONCOM PRO v2 - FINAL 1 CODE WITH ALL - XenFi + Emojis BW + Profile + Theme + Routers
import sqlite3, secrets, hashlib, datetime, random, os, smtplib
from email.mime.text import MIMEText
from flask import Flask, request, redirect, session, render_template_string, g
app = Flask(__name__)
app.secret_key = "roncom-pro-2026-secret-v2"
DB = "roncom.db"
MOMO_FEE = 100
PAPER_FEE = 30
EMAIL_USER = os.environ.get("EMAIL_USER", "")
EMAIL_PASS = os.environ.get("EMAIL_PASS", "")
def send_otp_email(to_email, code):
    if not EMAIL_USER or not EMAIL_PASS:
        print(f"OTP for {to_email}: {code}"); return False
    try:
        html = f"""<div style="font-family:Arial;max-width:520px;margin:auto;border:1px solid #e5e5e5;border-radius:12px;overflow:hidden"><div style="background:#e60000;padding:28px;text-align:center"><div style="color:#fff;font-size:28px;font-weight:900">RONCOM PRO</div></div><div style="padding:32px;text-align:center"><h2>Confirm it's you</h2><div style="background:#f4f4f4;padding:18px;font-size:34px;font-weight:900;letter-spacing:8px;color:#e60000">{code}</div></div></div>"""
        msg = MIMEText(html, "html"); msg["Subject"] = "RONCOM PRO - Your Login Code"; msg["From"] = f"RONCOM PRO <{EMAIL_USER}>"; msg["To"] = to_email
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
            server.login(EMAIL_USER, EMAIL_PASS); server.send_message(msg)
        return True
    except Exception as e:
        print("Email error:", e); print("OTP for", to_email, code, flush=True); return False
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
    c.execute("CREATE TABLE IF NOT EXISTS routers(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, name TEXT, location TEXT)")
    try: c.execute("ALTER TABLE owners ADD COLUMN email TEXT")
    except: pass
    c.execute("SELECT * FROM owners WHERE email='admin@roncom.com'")
    if not c.fetchone():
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
<style>body{font-family:Arial;background:#f8fafc;color:#111;margin:0}.sidebar{width:230px;background:#fff;position:fixed;top:0;bottom:0;padding:20px;border-right:1px solid #eee}.sidebar a{color:#111;display:block;padding:10px;text-decoration:none;border-radius:8px;filter:grayscale(1)}.sidebar a:hover{background:#f1f5f9}.main{margin-left:250px;padding:20px}.card{background:#fff;padding:16px;border-radius:12px;margin:8px;display:inline-block;min-width:180px;border:1px solid #eee}.btn{background:#e60000;color:#fff;padding:8px 14px;border:none;border-radius:8px;cursor:pointer;text-decoration:none;display:inline-block}input,select{padding:10px;border-radius:8px;border:1px solid #ddd;background:#fff;color:#111;width:100%;margin:6px 0}table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}th,td{padding:10px;text-align:left;border-bottom:1px solid #eee}.otp{font-size:32px;letter-spacing:8px;background:#fee2e2;color:#000;padding:10px;text-align:center;border-radius:10px}</style></head>
<body><div class='sidebar'><h2>RONCOM WiFi</h2>
<a href='/dashboard'>🏠 Dashboard</a><a href='/vouchers'>🎫 Vouchers</a><a href='/tenants'>👥 Rent / Tenants</a><a href='/monitor'>📡 Monitor Live</a><a href='/packages'>📦 Packages</a><a href='/transactions'>💳 Transactions</a><a href='/fees'>💸 My Fees</a>
{% if super %}<a href='/super'>👑 Super Admin</a>{% endif %}
<a href='/logout'>🚪 Logout</a></div><div class='main'>{{content|safe}}</div></body></html>
"""
def render(content, owner=None):
    return render_template_string(BASE, content=content, super=is_super(owner))
def xenfi_sidebar(o):
    return "<div class='side'><h2>RONCOM WiFi</h2><div onclick=\"document.getElementById('rMenu').style.display=document.getElementById('rMenu').style.display=='block'?'none':'block'\" style='border:1px solid #eee;border-radius:10px;padding:10px;cursor:pointer'> "+o['wifi_name']+" &#9662;</div><div id='rMenu' class='menu'><a href='/routers' style='color:#e60000'><b>+ Add Router</b></a><a href='/routers'>Manage Routers</a></div><a href='/dashboard' style='filter:grayscale(1)'><b>🏠 Dashboard</b></a><a href='/router' style='filter:grayscale(1)'>📡 Router</a><a href='/analytics' style='filter:grayscale(1)'>🗄️ Usage Analytics</a><a href='/support' style='filter:grayscale(1)'>🛟 Support Hub</a><a href='/sales' style='filter:grayscale(1)'>💱 Sales</a><a href='/float' style='filter:grayscale(1)'>👛 Float</a><a href='/users' style='filter:grayscale(1)'>👥 Users</a><a href='/packages' style='filter:grayscale(1)'>📦 Packages</a><a href='/transactions' style='filter:grayscale(1)'>💳 Transactions</a><a href='/disbursements' style='filter:grayscale(1)'>💸 Disbursements</a><a href='/pos' style='filter:grayscale(1)'>🏪 Agent PoS</a><a href='/vouchers' style='filter:grayscale(1)'>🎫 Vouchers</a><a href='/remote' style='filter:grayscale(1)'>🔗 Remote Access</a><a href='/settings' style='filter:grayscale(1)'>⚙️ Settings</a><a href='/billing' style='filter:grayscale(1)'>🧾 Billing</a><a href='/features' style='filter:grayscale(1)'>⭐ Features & Limits</a><a href='/logout' style='filter:grayscale(1)'>🚪 Logout</a></div>"
@app.route('/')
def home():
    return render("<h1>RONCOM PRO - Rent Your WiFi Billing System</h1><p>No monthly rent. Pay only per voucher: <b>MoMo 100 UGX</b> | <b>Paper 30 UGX</b></p><p>Secure Login with Email + OTP Code</p><a class='btn' href='/register'>Create Owner Account</a> <a class='btn' href='/login'>Login</a><p>Super Admin: admin@roncom.com / roncom123</p>")
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        d=db()
        try:
            d.execute("INSERT INTO owners(name,email,phone,wifi_name,password,created) VALUES(?,?,?,?,?,?)",(request.form['name'],request.form['email'],request.form['phone'],request.form['wifi_name'],h(request.form['password']),str(datetime.date.today()))); d.commit()
        except: return render("<p style='color:red'>Email already used.</p><a href='/register'>Try again</a>")
        oid=d.execute("SELECT id FROM owners WHERE email=?",(request.form['email'],)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit(); return redirect('/login')
    return render("<h2>Register as WiFi Owner</h2><form method='post'><input name='name' placeholder='Your Name' required><input type='email' name='email' placeholder='Email' required><input name='phone' placeholder='Phone' required><input name='wifi_name' placeholder='WiFi Name' required><input type='password' name='password' placeholder='Password' required><button class='btn'>Create My Dashboard</button></form>")
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        d=db(); o=d.execute("SELECT * FROM owners WHERE email=?",(request.form['email'],)).fetchone()
        if not o: return render("<p style='color:red'>Wrong email/password</p><a href='/login'>Try again</a>")
        code = str(random.randint(100000,999999))
        session['pending_owner_id']=o['id']; session['pending_email']=o['email']; session['otp_code']=code; session['otp_verified']=False
        send_otp_email(o['email'], code); return redirect('/verify-otp')
    return render("<h2>Login with Email</h2><form method='post'><input type='email' name='email' placeholder='Email' required><input type='password' name='password' placeholder='Password'><button class='btn'>Send OTP Code</button></form>")
@app.route('/verify-otp', methods=['GET','POST'])
def verify_otp():
    if 'pending_owner_id' not in session: return redirect('/login')
    if request.method=='POST':
        if request.form['otp'] == session.get('otp_code'):
            session['owner_id']=session.pop('pending_owner_id'); session['otp_verified']=True; session.pop('otp_code',None); return redirect('/dashboard')
        return render(f"<p style='color:red'>Wrong OTP.</p><p>Demo OTP: <b>{session.get('otp_code')}</b></p><form method='post'><input name='otp' placeholder='Enter 6-digit OTP' required><button class='btn'>Verify OTP</button></form>")
    demo = f"<div class='otp'>Demo OTP: {session.get('otp_code')}</div>" if not EMAIL_USER else "<p>OTP sent to your email.</p>"
    return render(f"<h2>Enter OTP Code</h2><p>We sent a code to <b>{session.get('pending_email')}</b></p>{demo}<form method='post'><input name='otp' placeholder='Enter 6-digit OTP' required><button class='btn'>Verify & Login</button></form>")
@app.route('/logout')
def logout(): session.clear(); return redirect('/')
@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    routers=d.execute("SELECT * FROM routers WHERE owner_id=?", (o['id'],)).fetchall()
    rlist=""
    for r in routers: rlist+="<div style='padding:8px;border-bottom:1px solid #eee'>"+r['name']+" - "+r['location']+"</div>"
    if not rlist: rlist="<div style='padding:8px'>"+o['wifi_name']+" - Main</div>"
    rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    vouchers=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()['c']
    online=d.execute("SELECT COUNT(*) c FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchone()['c']
    tenants=d.execute("SELECT COUNT(*) c FROM tenants WHERE owner_id=?", (o['id'],)).fetchone()['c']
    bal=int(rev)-int(fees)
    sales=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 5", (o['id'],)).fetchall()
    recent=""
    for s in sales: recent+="<div style='display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #eee'><div><b>Sale #"+str(s['id'])+"</b></div><b>+UGX "+str(s['net'])+"</b></div>"
    if not recent: recent="<p>No sales yet. Create a voucher to start.</p>"
    html="<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{margin:0;font-family:Arial;color:#111;background:#f8fafc} body.dark{background:#0f172a;color:white} body.dark .box,body.dark .card,body.dark .mini,body.dark .side{background:#1e293b!important;color:white!important;border-color:#334155!important} .wrap{display:flex} .side{width:240px;background:white;border-right:1px solid #eee;padding:15px;min-height:100vh} .side a{display:block;color:#111;text-decoration:none;padding:10px 5px;font-size:16px} body.dark .side a{color:white} .main{flex:1;padding:15px} .box{background:white;border:1px solid #eee;border-radius:12px;padding:15px;margin-bottom:12px} .row{display:flex;gap:10px} .mini{border:1px solid #eee;border-radius:10px;padding:10px;flex:1;text-align:center;background:white} .cards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:12px} .card{background:white;border:1px solid #eee;border-radius:12px;padding:15px} button{background:#e60000;color:white;border:0;padding:10px 16px;border-radius:8px} .menu{display:none;background:white;border:1px solid #eee;border-radius:10px;padding:10px;margin-top:5px} body.dark .menu{background:#1e293b;color:white} @media(max-width:700px){.side{display:none}}</style></head><body>"
    html+="<div class='wrap'>"+xenfi_sidebar(o).replace("<div id='rMenu' class='menu'><a", "<div id='rMenu' class='menu'>"+rlist+"<a")
    html+="<div class='main'><div style='display:flex;justify-content:space-between;align-items:center;position:relative'><h1>Dashboard</h1><div style='display:flex;gap:10px;align-items:center'><button onclick=\"document.getElementById('themeMenu').style.display=document.getElementById('themeMenu').style.display=='block'?'none':'block'\">Theme</button><div onclick=\"document.getElementById('profileMenu').style.display=document.getElementById('profileMenu').style.display=='block'?'none':'block'\" style='width:40px;height:40px;border-radius:50%;background:#e60000;color:white;display:flex;align-items:center;justify-content:center;font-weight:bold;cursor:pointer'>"+o['name'][0].upper()+"</div></div><div id='profileMenu' class='menu' style='position:absolute;right:0;top:50px;width:240px'><div style='display:flex;gap:10px;align-items:center;padding:8px'><div style='width:40px;height:40px;border-radius:50%;background:#e60000;color:white;display:flex;align-items:center;justify-content:center;font-weight:bold'>"+o['name'][0].upper()+"</div><div><b>"+o['name']+"</b><br><small>"+o['email']+"</small></div></div><a href='/account' style='display:block;padding:10px;text-decoration:none;color:#111'>Manage account</a><a href='/download-app' style='display:block;padding:10px;text-decoration:none;color:#111'>Download App</a><a href='/logout' style='display:block;padding:10px;text-decoration:none;color:#111'>Sign out</a></div><div id='themeMenu' class='menu' style='position:absolute;right:0;top:45px'><div onclick=\"document.body.classList.remove('dark')\">Light</div><div onclick=\"document.body.classList.add('dark')\">Dark</div><div onclick=\"if(window.matchMedia('(prefers-color-scheme: dark)').matches){document.body.classList.add('dark')}else{document.body.classList.remove('dark')}\">System</div></div></div><div class='box'>Dec 1, 2026 - Dec 18, 2026</div>"
    html+="<div class='cards'><div class='card'><p>Net Sales</p><h2>UGX "+str(rev)+"</h2><small>MM: UGX 0 | Vouchers: UGX "+str(rev)+"</small></div><div class='card'><p>Vouchers Sales</p><h2>UGX "+str(rev)+"</h2><small>Total sales from physical vouchers</small></div><div class='card'><p>Balance</p><h2>UGX "+str(bal)+"</h2><small>Net balance on account</small></div><div class='card'><p>Users</p><h2>"+str(tenants)+"</h2><small>Vouchers: "+str(vouchers)+" | Online: "+str(online)+"</small></div></div>"
    html+="<div class='box'><div style='display:flex;justify-content:space-between'><p>System Insights</p><b style='color:green'>Online</b></div><div class='row'><div class='mini'><b>"+str(online)+" Active</b></div><div class='mini'><b>17% CPU</b></div><div class='mini'><b>276.07 GB Data Usage</b></div></div></div>"
    html+="<div class='box'><h2>Overview</h2><small>Dec 1, 2026 - Dec 18, 2026</small><br><br><button style='border-radius:20px'>Totals</button><div style='display:flex;align-items:flex-end;gap:8px;height:80px;margin-top:10px'><div style='background:#e60000;width:30px;height:40px'></div><div style='background:#e60000;width:30px;height:65px'></div><div style='background:#e60000;width:30px;height:80px'></div><div style='background:#e60000;width:30px;height:50px'></div><div style='background:#e60000;width:30px;height:30px'></div></div><small>Proceeds | Commission | Gross Revenue</small></div>"
    html+="<div class='box'><h2>Recent Sales</h2><small>You made "+str(len(sales))+" sales today.</small>"+recent+"</div>"
    html+="<a href='/vouchers'><button>Create Voucher</button></a> <a href='/packages'><button>Manage Packages</button></a></div></div></body></html>"
    return html
@app.route('/account')
def account_page():
    o=current_owner()
    if not o: return redirect('/login')
    return render(f"<h1>Manage Account</h1><p>Name: {o['name']}</p><p>Email: {o['email']}</p><p>Phone: {o['phone']}</p><p>WiFi: {o['wifi_name']}</p><a class='btn' href='/dashboard'>Back</a> <a class='btn' href='/logout'>Sign out</a>",o)
@app.route('/download-app')
def download_app():
    o=current_owner()
    if not o: return redirect('/login')
    return render("<h1>Download App</h1><p>RONCOM WiFi App coming soon for Android.</p><a class='btn' href='/dashboard'>Back</a>",o)
@app.route('/routers', methods=['GET','POST'])
def routers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO routers(owner_id,name,location) VALUES(?,?,?)", (o['id'], request.form['name'], request.form['location'])); d.commit(); return redirect('/dashboard')
    rows=d.execute("SELECT * FROM routers WHERE owner_id=?", (o['id'],)).fetchall()
    h="<h1>Routers</h1><form method='POST'><input name='name' placeholder='Router Name e.g. Router 2 - Shop' required><input name='location' placeholder='Location e.g. Kampala'><button class='btn'>Add Router</button></form><hr>"
    for r in rows: h+="<div>"+r['name']+" - "+r['location']+"</div>"
    if not rows: h+="<p>No extra routers yet. Your first router is: "+o['wifi_name']+"</p>"
    h+="<br><a href='/dashboard'>Back to Dashboard</a>"
    return render(h,o)
@app.route('/router')
def router_page():
    o=current_owner()
    if not o: return redirect('/login')
    return render(f"<h1>Router</h1><p>Main Router: <b>{o['wifi_name']}</b></p><p>Status: Online</p><a class='btn' href='/routers'>Add / Manage Routers</a><br><br><a href='/dashboard'>Back</a>",o)
@app.route('/analytics')
def analytics():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); online=d.execute("SELECT COUNT(*) c FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchone()['c']
    return render(f"<h1>Usage Analytics</h1><p>Online Now: <b>{online}</b></p><a href='/dashboard'>Back</a>",o)
@app.route('/support')
def support():
    o=current_owner()
    if not o: return redirect('/login')
    return render("<h1>Support Hub</h1><p>WhatsApp RONCOM: 0700000000</p><a href='/dashboard'>Back</a>",o)
@app.route('/sales')
def sales_page():
    o=current_owner()
    if not o: return redirect('/login')
    return redirect('/transactions')
@app.route('/float')
def float_page():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    return render(f"<h1>Float</h1><h2>Balance: UGX {rev}</h2><a href='/dashboard'>Back</a>",o)
@app.route('/users')
def users_page():
    o=current_owner()
    if not o: return redirect('/login')
    return redirect('/tenants')
@app.route('/disbursements')
def disbursements():
    o=current_owner()
    if not o: return redirect('/login')
    return render("<h1>Disbursements</h1><p>No disbursements yet.</p><a href='/dashboard'>Back</a>",o)
@app.route('/pos')
def pos_page():
    o=current_owner()
    if not o: return redirect('/login')
    return render("<h1>Agent PoS</h1><p>Use Vouchers for now.</p><a class='btn' href='/vouchers'>Go to Vouchers</a>",o)
@app.route('/remote')
def remote_page():
    o=current_owner()
    if not o: return redirect('/login')
    return render("<h1>Remote Access</h1><p>Coming soon.</p><a href='/dashboard'>Back</a>",o)
@app.route('/settings')
def settings_page():
    o=current_owner()
    if not o: return redirect('/login')
    return render(f"<h1>Settings</h1><p>Name: {o['name']}</p><p>Email: {o['email']}</p><p>WiFi: {o['wifi_name']}</p><a href='/dashboard'>Back</a>",o)
@app.route('/billing')
def billing_page():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    return render(f"<h1>Billing</h1><p>Total Fees Paid: UGX {fees}</p><a href='/dashboard'>Back</a>",o)
@app.route('/features')
def features_page():
    o=current_owner()
    if not o: return redirect('/login')
    return render("<h1>Features & Limits</h1><p>Plan: RONCOM PRO - No monthly rent, pay per voucher.</p><a href='/dashboard'>Back</a>",o)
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
        d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],pkg['price'],fee,pkg['price']-fee,typ,f"Voucher {code} - {pkg['name']}",str(datetime.datetime.now()))); d.commit(); return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 50", (o['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']}</option>" for p in pkgs])
    content=f"<h1>🎫 Vouchers</h1><p>Fee: MoMo 100 | Paper 30</p><form method='post'><select name='package_id'>{opts}</select><select name='type'><option>Mobile Money</option><option>Paper</option></select><button class='btn'>Generate Voucher</button></form><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>Fee</th><th>You Get</th><th>Status</th></tr>"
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
    content="<h1>👥 Rent / Tenants</h1><form method='post'><input name='name' placeholder='Tenant Name' required><input name='phone' placeholder='Phone' required><input name='room' placeholder='House / Room' required><select name='plan'><option>Monthly</option><option>Weekly</option></select><input name='price' placeholder='Rent Price' required><input type='date' name='due' required><label><input type='checkbox' name='paid' style='width:auto'> Paid?</label><button class='btn'>Add Tenant</button></form><table><tr><th>Name</th><th>Phone</th><th>Room</th><th>Plan</th><th>Rent</th><th>Due</th><th>Paid</th><th>Action</th></tr>"
    for t in ts:
        paid="Paid" if t['paid'] else "NOT PAID"
        content+=f"<tr><td>{t['name']}</td><td>{t['phone']}</td><td>{t['room']}</td><td>{t['plan']}</td><td>{t['price']}</td><td>{t['due_date']}</td><td>{paid}</td><td><a class='btn' href='/tenant/block/{t['id']}'>Block</a> <a class='btn' href='/tenant/pay/{t['id']}'>Mark Paid</a></td></tr>"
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
    for x in s: content+=f"<tr><td>{x['voucher_code']}</td><td>{x['user_ip']}</td><td>{x['data_used_mb']} MB</td><td>{x['started']}</td><td><a class='btn' href='/disconnect/{x['id']}'>Disconnect</a></td></tr>"
    return render(content+"</table>",o)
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
    c="<h1>📦 Packages</h1><table><tr><th>Name</th><th>Price</th><th>Duration</th></tr>"
    for p in ps: c+=f"<tr><td>{p['name']}</td><td>{p['price']}</td><td>{p['duration']}</td></tr>"
    return render(c+"</table>",o)
@app.route('/transactions')
def trans():
    o=current_owner(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 100", (o['id'],)).fetchall()
    c="<h1>💳 Transactions</h1><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>Fee</th><th>You Get</th></tr>"
    for t in ts: c+=f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']}</td><td>{t['fee']}</td><td><b>{t['net']}</b></td></tr>"
    return render(c+"</table>",o)
@app.route('/fees')
def fees():
    o=current_owner(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=?", (o['id'],)).fetchall()
    total=sum(t['fee'] for t in ts)
    return render(f"<h1>💸 Fees You Paid</h1><h2>Total: UGX {total}</h2><p>MoMo: 100 | Paper: 30 | No monthly rent</p>",o)
@app.route('/super')
def super_admin():
    o=current_owner()
    if not is_super(o): return redirect('/dashboard')
    d=db(); owners=d.execute("SELECT * FROM owners WHERE email!='admin@roncom.com'").fetchall()
    c="<h1>👑 Super Admin</h1><table><tr><th>Owner</th><th>Email</th><th>WiFi</th><th>Vouchers</th><th>Your Fees</th><th>Revenue</th></tr>"
    for ow in owners:
        vc=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (ow['id'],)).fetchone()['c']
        fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (ow['id'],)).fetchone()['s']
        rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (ow['id'],)).fetchone()['s']
        c+=f"<tr><td>{ow['name']}<br>{ow['phone']}</td><td>{ow['email']}</td><td>{ow['wifi_name']}</td><td>{vc}</td><td><b>UGX {fees}</b></td><td>UGX {rev}</td></tr>"
    return render(c+"</table>",o)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
