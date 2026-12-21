# RONCOM PRO - COMPLETE FINAL - RED THEME - Zenfi Style
# ALL LINKS WORKING: Dashboard, Vouchers, Tenants, Monitor, Packages, Transactions, Fees, Super Admin
import sqlite3, secrets, hashlib, datetime
from flask import Flask, request, redirect, session, render_template_string, g

app = Flask(__name__)
app.secret_key = "roncom-pro-2026-final-red"
DB = "roncom.db"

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
    c.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, momo_fee INTEGER DEFAULT 100, paper_fee INTEGER DEFAULT 30)")
    c.execute("CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY, name TEXT, phone TEXT UNIQUE, wifi_name TEXT, location TEXT, password TEXT, status TEXT DEFAULT 'active', created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY, owner_id INTEGER, code TEXT UNIQUE, package TEXT, price INTEGER, type TEXT, fee INTEGER, owner_gets INTEGER, status TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tenants(id INTEGER PRIMARY KEY, owner_id INTEGER, name TEXT, phone TEXT, room TEXT, plan TEXT, price INTEGER, due_date TEXT, paid INTEGER DEFAULT 0, status TEXT DEFAULT 'active')")
    c.execute("CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, owner_id INTEGER, voucher_code TEXT, user_ip TEXT, data_used_mb INTEGER DEFAULT 0, online INTEGER DEFAULT 1, started TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY, owner_id INTEGER, name TEXT, price INTEGER, duration TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, owner_id INTEGER, amount INTEGER, fee INTEGER, net INTEGER, type TEXT, description TEXT, created TEXT)")
    c.execute("SELECT * FROM settings WHERE id=1")
    if not c.fetchone(): c.execute("INSERT INTO settings(id,momo_fee,paper_fee) VALUES(1,100,30)")
    c.execute("SELECT * FROM owners WHERE phone='0700000000'")
    if not c.fetchone():
        c.execute("INSERT INTO owners(name,phone,wifi_name,location,password,status,created) VALUES(?,?,?,?,?,?,?)",("RONCOM Super Admin","0700000000","RONCOM","Kampala",hashlib.sha256(b"roncom123").hexdigest(),"active",str(datetime.date.today())))
    d.commit(); d.close()
init()

def h(p): return hashlib.sha256(p.encode()).hexdigest()
def get_settings():
    d=sqlite3.connect(DB); d.row_factory=sqlite3.Row
    s=d.execute("SELECT * FROM settings WHERE id=1").fetchone(); d.close(); return s
def me():
    if 'owner_id' not in session: return None
    return db().execute("SELECT * FROM owners WHERE id=?", (session['owner_id'],)).fetchone()
def is_super(o): return o and o['phone']=='0700000000'

BASE = """
<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<style>
body{font-family:Arial;background:#F8F8F8;color:#111;margin:0}
.topbar{background:#fff;padding:14px 20px;font-weight:800;font-size:22px;color:#D90429;box-shadow:0 1px 4px rgba(0,0,0,.08);display:flex;justify-content:space-between;align-items:center}
.topbar span{color:#111}.topbar a{font-size:13px;color:#D90429;text-decoration:none;font-weight:700}
.sidebar{width:240px;background:#1A0000;position:fixed;top:54px;bottom:0;padding:16px;overflow-y:auto}
.sidebar a{color:#FECACA;display:block;padding:11px;text-decoration:none;border-radius:10px;margin:4px 0;font-size:14px}
.sidebar a:hover{background:#D90429;color:#fff}
.sidebar .sec{color:#fff;font-size:11px;font-weight:800;letter-spacing:1px;margin:16px 8px 6px}
.main{margin-left:240px;padding:20px}
.card{background:#fff;padding:16px;border-radius:12px;display:inline-block;min-width:180px;margin:6px;box-shadow:0 1px 4px rgba(0,0,0,.06);border-top:4px solid #D90429;vertical-align:top}
.card.black{border-top-color:#111}.card.green{border-top-color:#16A34A}.card.orange{border-top-color:#FF6B00}
.card h3{margin:0;font-size:12px;color:#64748B}.card h2{margin:6px 0;font-size:24px;color:#111}.card p{margin:0;color:#64748B;font-size:12px}
.btn{background:#D90429;color:#fff;padding:10px 16px;border:none;border-radius:10px;text-decoration:none;display:inline-block;font-weight:700;font-size:14px}
.btn-black{background:#111}.btn-red{background:#D90429}.btn-green{background:#16A34A}.btn-grey{background:#E2E8F0;color:#111}
input,select{padding:11px;border-radius:10px;border:1px solid #CBD5E1;width:100%;margin:6px 0;background:#fff}
label{font-size:13px;font-weight:700;color:#334155}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}
th{background:#1A0000;color:#fff;padding:11px;text-align:left;font-size:13px}td{padding:11px;border-bottom:1px solid #E2E8F0;font-size:14px}
.box{background:#fff;padding:20px;border-radius:12px;margin:10px 0;box-shadow:0 1px 4px rgba(0,0,0,.06)}
.badge{padding:4px 10px;border-radius:20px;font-size:12px;font-weight:700}.bg{background:#DCFCE7;color:#166534}.br{background:#FEE2E2;color:#991B1B}
@media(max-width:750px){.sidebar{position:relative;width:100%;top:0}.main{margin-left:0}}
</style></head>
<body><div class='topbar'><div>RONCOM <span>PRO</span></div><div><a href='/'>🏠 Home</a> &nbsp; <a href='/dashboard'>📊 Dashboard</a></div></div>
<div class='sidebar'><div class='sec'>MAIN MENU</div>
<a href='/dashboard'>📊 Dashboard</a><a href='/vouchers'>🎟️ Vouchers</a><a href='/tenants'>🏠 Rent / Tenants</a><a href='/monitor'>📡 Monitor Live</a><a href='/packages'>📦 Packages</a><a href='/transactions'>💰 Transactions</a><a href='/fees'>💸 My Fees</a>
{% if super %}<div class='sec'>👑 SUPER ADMIN</div><a href='/super'>👑 All Owners</a><a href='/super/vouchers'>🎟️ All Vouchers</a><a href='/super/monitor'>📡 All Online</a><a href='/super/fees'>💸 Fee Report</a><a href='/super/settings'>⚙️ Settings</a>{% endif %}
<div class='sec'>ACCOUNT</div><a href='/logout'>🚪 Logout</a></div><div class='main'>{{content|safe}}</div></body></html>
"""
def render(c,o=None): return render_template_string(BASE,content=c,super=is_super(o))

@app.route('/')
def home():
    s=get_settings()
    return render(f"<div class='box'><h1 style='color:#D90429;margin:0'>RONCOM <span style='color:#111'>PRO</span> - WiFi Billing System</h1><p>No monthly rent. Pay only per voucher: <b style='color:#D90429'>MoMo {s['momo_fee']} UGX | Paper {s['paper_fee']} UGX</b></p><a class='btn' href='/register'>Create Owner Account</a> <a class='btn btn-black' href='/login'>Login</a><p style='color:#64748B'>Super Admin: 0700000000 / roncom123<br>Customer Login: <a href='/connect?code=TEST'>/connect?code=YOURCODE</a></p></div>")

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        if request.form['password']!=request.form['confirm_password']:
            return render("<div class='box'><p style='color:red'>❌ Passwords do not match</p><a href='/register'>Go back</a></div>")
        if len(request.form['password'])<4:
            return render("<div class='box'><p style='color:red'>❌ Password min 4 chars</p><a href='/register'>Go back</a></div>")
        d=db()
        if d.execute("SELECT * FROM owners WHERE phone=?", (request.form['phone'],)).fetchone():
            return render("<div class='box'><p style='color:red'>❌ Phone already registered! <a href='/login'>Login</a></p></div>")
        d.execute("INSERT INTO owners(name,phone,wifi_name,location,password,status,created) VALUES(?,?,?,?,?,?,?)",(request.form['name'],request.form['phone'],request.form['wifi_name'],request.form['location'],h(request.form['password']),"active",str(datetime.date.today()))); d.commit()
        oid=d.execute("SELECT id FROM owners WHERE phone=?", (request.form['phone'],)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit(); return redirect('/login')
    return render("""<div class='box'><h2 style='color:#D90429'>Register as WiFi Owner</h2><form method='post'>
    <label>Your Full Name</label><input name='name' placeholder='Your Full Name' required>
    <label>Phone</label><input name='phone' placeholder='Phone e.g. 0771234567' required>
    <label>WiFi Name</label><input name='wifi_name' placeholder='WiFi Name e.g. JOHN-WIFI' required>
    <label>Location</label><input name='location' placeholder='Location e.g. Kampala, Mbarara' required>
    <label>Password</label><input type='password' name='password' placeholder='Password' required>
    <label>Confirm Password</label><input type='password' name='confirm_password' placeholder='Confirm Password' required>
    <button class='btn'>Create My Dashboard</button></form><p><a href='/login'>Already have account? Login</a></p></div>""")

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        o=db().execute("SELECT * FROM owners WHERE phone=? AND password=?", (request.form['phone'],h(request.form['password']))).fetchone()
        if o:
            if o['status']!='active': return render("<div class='box'><p style='color:red'>❌ Suspended. Contact RONCOM.</p><a href='/login'>Try again</a></div>")
            session['owner_id']=o['id']; return redirect('/dashboard')
        return render("<div class='box'><p style='color:red'>Wrong phone/password</p><a href='/login'>Try again</a></div>")
    return render("<div class='box'><h2 style='color:#D90429'>Login</h2><form method='post'><label>Phone</label><input name='phone' placeholder='Phone' required><label>Password</label><input type='password' name='password' placeholder='Password' required><button class='btn'>Login</button></form><p><a href='/register'>No account? Register</a></p></div>")
@app.route('/logout')
def logout(): session.clear(); return redirect('/')

@app.route('/dashboard')
def dashboard():
    o=me()
    if not o: return redirect('/login')
    d=db()
    if is_super(o):
        owners=d.execute("SELECT * FROM owners").fetchall()
        fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions").fetchone()['s']
        total=d.execute("SELECT COUNT(*) c FROM vouchers").fetchone()['c']
        online=d.execute("SELECT COUNT(*) c FROM sessions WHERE online=1").fetchone()['c']
        today=str(datetime.date.today())
        today_fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE created LIKE ?", (today+'%',)).fetchone()['s']
        c=f"<h2 style='margin:0'>👑 Super Admin Dashboard</h2><p style='color:#64748B'>Welcome back, RONCOM</p><div class='card'><h3>TOTAL FEES EARNED</h3><h2 style='color:#D90429'>UGX {fees}</h2><p>Your money</p></div><div class='card black'><h3>TODAY'S FEES</h3><h2>UGX {today_fees}</h2><p>Today</p></div><div class='card green'><h3>TOTAL VOUCHERS</h3><h2>{total}</h2><p>All owners</p></div><div class='card black'><h3>WIFI OWNERS</h3><h2>{len(owners)-1}</h2><p>Registered</p></div><div class='card'><h3>ONLINE NOW</h3><h2>🟢 {online}</h2><p>All WiFis</p></div><div class='box'><h3>All Owners</h3><table><tr><th>Name</th><th>WiFi</th><th>Location</th><th>Phone</th><th>Status</th><th>Action</th></tr>"
        for x in owners:
            if x['phone']!='0700000000':
                b="<span class='badge bg'>Active</span>" if x['status']=='active' else "<span class='badge br'>Suspended</span>"
                c+=f"<tr><td><b>{x['name']}</b></td><td>{x['wifi_name']}</td><td>{x['location'] or ''}</td><td>{x['phone']}</td><td>{b}</td><td><a class='btn' href='/super/view/{x['id']}'>View</a></td></tr>"
        return render(c+"</table></div>",o)
    v=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()['c']
    myfees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    myrev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    online=d.execute("SELECT COUNT(*) c FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchone()['c']
    tenants=d.execute("SELECT COUNT(*) c FROM tenants WHERE owner_id=?", (o['id'],)).fetchone()['c']
    return render(f"<h2 style='margin:0'>Welcome, {o['name']}</h2><p style='color:#64748B'>{o['wifi_name']} • 📍 {o['location'] or ''} • 🟢 Online: {online}</p><div class='card green'><h3>MY REVENUE</h3><h2>UGX {myrev}</h2></div><div class='card'><h3>FEES PAID</h3><h2 style='color:#D90429'>UGX {myfees}</h2></div><div class='card'><h3>VOUCHERS</h3><h2>{v}</h2></div><div class='card black'><h3>TENANTS</h3><h2>{tenants}</h2></div><br><a class='btn' href='/vouchers'>+ Create Voucher</a> <a class='btn btn-black' href='/tenants'>+ Add Tenant</a> <a class='btn btn-grey' href='/monitor'>Monitor Live</a> <a class='btn btn-grey' href='/packages'>Packages</a>",o)

@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o=me()
    if not o: return redirect('/login')
    d=db(); s=get_settings()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?", (request.form['package_id'], o['id'])).fetchone()
        if not pkg: return render("<div class='box'><p style='color:red'>Invalid package. Go to Packages and create one.</p><a href='/packages'>Go to Packages</a></div>")
        typ=request.form['type']; fee=s['momo_fee'] if typ=='Mobile Money' else s['paper_fee']
        code=secrets.token_hex(3).upper()
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(o['id'],code,pkg['name'],pkg['price'],typ,fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
        d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],pkg['price'],fee,pkg['price']-fee,typ,f"Voucher {code} - {pkg['name']}",str(datetime.datetime.now())))
        d.commit(); return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 100", (o['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']} - {p['duration']}</option>" for p in pkgs]) or "<option value=''>No packages - Create in Packages</option>"
    c=f"<div class='box'><h2>Vouchers</h2><p>Fee: MoMo {s['momo_fee']} | Paper {s['paper_fee']} - You keep the rest</p><form method='post'><label>Select Package</label><select name='package_id'>{opts}</select><label>Type</label><select name='type'><option>Mobile Money</option><option>Paper</option></select><button class='btn'>Generate Voucher</button></form><p>Customer link: <b>https://type-roncom-wifi.onrender.com/connect?code=CODE</b></p></div><div class='box'><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>Fee</th><th>You Get</th><th>Status</th><th>Login Link</th></tr>"
    for v in vs: c+=f"<tr><td><b>{v['code']}</b></td><td>{v['package']}</td><td>{v['price']}</td><td>{v['type']}</td><td>{v['fee']}</td><td>{v['owner_gets']}</td><td>{v['status']}</td><td><a href='/connect?code={v['code']}'>Test Login</a></td></tr>"
    return render(c+"</table></div>",o)

@app.route('/packages', methods=['GET','POST'])
def packages():
    o=me()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],request.form['duration'])); d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    c="<div class='box'><h2>📦 Packages</h2><p>Create your own packages. Vouchers use these packages.</p><form method='post'><label>Package Name</label><input name='name' placeholder='e.g. Daily Fast' required><label>Price UGX</label><input name='price' type='number' placeholder='e.g. 1500' required><label>Duration</label><select name='duration'><option value='3h'>3 Hours</option><option value='24h'>24 Hours / Daily</option><option value='3d'>3 Days</option><option value='7d'>Weekly</option><option value='30d'>Monthly</option></select><button class='btn'>Add Package</button></form></div><div class='box'><table><tr><th>Name</th><th>Price</th><th>Duration</th><th>Action</th></tr>"
    for p in ps: c+=f"<tr><td>{p['name']}</td><td>UGX {p['price']}</td><td>{p['duration']}</td><td><a class='btn btn-red' href='/package/delete/{p['id']}'>Delete</a></td></tr>"
    return render(c+"</table></div>",o)
@app.route('/package/delete/<int:id>')
def del_pkg(id):
    o=me(); d=db(); d.execute("DELETE FROM packages WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/packages')

@app.route('/tenants', methods=['GET','POST'])
def tenants():
    o=me()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO tenants(owner_id,name,phone,room,plan,price,due_date,paid) VALUES(?,?,?,?,?,?,?,?)",(o['id'],request.form['name'],request.form['phone'],request.form['room'],request.form['plan'],request.form['price'],request.form['due'],1 if 'paid' in request.form else 0)); d.commit(); return redirect('/tenants')
    ts=d.execute("SELECT * FROM tenants WHERE owner_id=?", (o['id'],)).fetchall()
    content="<div class='box'><h2>Rent / Tenants</h2><form method='post'><input name='name' placeholder='Tenant Name' required><input name='phone' placeholder='Phone' required><input name='room' placeholder='House / Room' required><select name='plan'><option>Monthly</option><option>Weekly</option></select><input name='price' placeholder='Rent Price e.g. 20000' required><input type='date' name='due' required><label><input type='checkbox' name='paid' style='width:auto'> Paid?</label><button class='btn'>Add Tenant</button></form></div><div class='box'><table><tr><th>Name</th><th>Phone</th><th>Room</th><th>Plan</th><th>Rent</th><th>Due</th><th>Paid</th><th>Action</th></tr>"
    for t in ts:
        paid="✅ Paid" if t['paid'] else "🔴 NOT PAID"
        content+=f"<tr><td>{t['name']}</td><td>{t['phone']}</td><td>{t['room']}</td><td>{t['plan']}</td><td>{t['price']}</td><td>{t['due_date']}</td><td>{paid}</td><td><a class='btn btn-red' href='/tenant/block/{t['id']}'>Block</a> <a class='btn btn-green' href='/tenant/pay/{t['id']}'>Mark Paid</a></td></tr>"
    return render(content+"</table></div>",o)
@app.route('/tenant/block/<int:id>')
def block_tenant(id):
    o=me(); d=db(); d.execute("UPDATE tenants SET status='blocked', paid=0 WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/tenants')
@app.route('/tenant/pay/<int:id>')
def pay_tenant(id):
    o=me(); d=db(); d.execute("UPDATE tenants SET paid=1, status='active' WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/tenants')

@app.route('/monitor')
def monitor():
    o=me()
    if not o: return redirect('/login')
    d=db(); s=d.execute("SELECT * FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchall()
    content=f"<div class='box'><h2>📡 Live Monitor - {o['wifi_name']}</h2><p>Online Now: <b>{len(s)}</b></p><table><tr><th>Voucher</th><th>IP</th><th>Data</th><th>Started</th><th>Action</th></tr>"
    for x in s: content+=f"<tr><td>{x['voucher_code']}</td><td>{x['user_ip']}</td><td>{x['data_used_mb']} MB</td><td>{x['started']}</td><td><a class='btn btn-red' href='/disconnect/{x['id']}'>Disconnect</a></td></tr>"
    return render(content+"</table><p>Customer login link: <b>/connect?code=VOUCHERCODE</b></p></div>",o)
@app.route('/disconnect/<int:id>')
def disc(id):
    o=me(); d=db()
    if is_super(o): d.execute("UPDATE sessions SET online=0 WHERE id=?", (id,))
    else: d.execute("UPDATE sessions SET online=0 WHERE id=? AND owner_id=?", (id,o['id']))
    d.commit(); return redirect('/monitor')
@app.route('/connect')
def connect():
    code=request.args.get('code','')
    if not code:
        return render("<div class='box'><h2>Enter Voucher Code</h2><form><input name='code' placeholder='Enter voucher code e.g. A1B2C3' required><button class='btn'>Connect</button></form><p>Or use link: /connect?code=YOURCODE</p></div>")
    d=db(); v=d.execute("SELECT * FROM vouchers WHERE code=?", (code,)).fetchone()
    if not v: return render(f"<div class='box'><p style='color:red'>❌ Invalid voucher code: {code}</p><a href='/connect'>Try again</a></div>")
    if v['status']=='used': return render(f"<div class='box'><p style='color:red'>❌ Voucher {code} already used</p><a href='/connect'>Try another</a></div>")
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,str(datetime.datetime.now()))); d.execute("UPDATE vouchers SET status='used' WHERE code=?", (code,)); d.commit()
    return render(f"<div class='box'><h2 style='color:#16A34A'>✅ Connected!</h2><p>Voucher <b>{code}</b> - {v['package']} - UGX {v['price']}</p><p>You are now online. Enjoy RONCOM WiFi!</p></div>")

@app.route('/transactions')
def trans():
    o=me(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 100", (o['id'],)).fetchall()
    c="<div class='box'><h2>Transactions</h2><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>RONCOM Fee</th><th>You Get</th></tr>"
    for t in ts: c+=f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']}</td><td>{t['fee']}</td><td><b>{t['net']}</b></td></tr>"
    return render(c+"</table></div>",o)
@app.route('/fees')
def fees():
    o=me(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=?", (o['id'],)).fetchall()
    total=sum(t['fee'] for t in ts)
    return render(f"<div class='box'><h2>Fees You Paid to RONCOM</h2><h1 style='color:#D90429'>UGX {total}</h1><p>MoMo 100 / Paper 30 per voucher</p></div>",o)

@app.route('/super')
def super_admin():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); owners=d.execute("SELECT * FROM owners WHERE phone!='0700000000' ORDER BY id DESC").fetchall()
    c="<div class='box'><h2>👑 Super Admin - All WiFi Owners</h2><table><tr><th>Owner</th><th>WiFi / Location</th><th>Vouchers</th><th>Your Fees</th><th>Their Revenue</th><th>Status</th><th>Action</th></tr>"
    for ow in owners:
        vc=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (ow['id'],)).fetchone()['c']
        fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (ow['id'],)).fetchone()['s']
        rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (ow['id'],)).fetchone()['s']
        c+=f"<tr><td><b>{ow['name']}</b><br>{ow['phone']}</td><td>{ow['wifi_name']}<br>{ow['location'] or ''}</td><td>{vc}</td><td><b style='color:#D90429'>UGX {fees}</b></td><td>UGX {rev}</td><td>{ow['status']}</td><td><a class='btn' href='/super/view/{ow['id']}'>View</a></td></tr>"
    return render(c+"</table></div>",o)
@app.route('/super/view/<int:id>')
def super_view(id):
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); ow=d.execute("SELECT * FROM owners WHERE id=?", (id,)).fetchone()
    if not ow: return "Owner not found"
    vc=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (id,)).fetchone()['c']
    fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (id,)).fetchone()['s']
    rev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (id,)).fetchone()['s']
    online=d.execute("SELECT COUNT(*) c FROM sessions WHERE owner_id=? AND online=1", (id,)).fetchone()['c']
    return render(f"<div class='box'><h2>{ow['name']} - {ow['wifi_name']}</h2><p>Phone: {ow['phone']} | Location: {ow['location'] or ''} | Joined: {ow['created']} | Status: {ow['status']}</p><div class='card'><h3>VOUCHERS</h3><h2>{vc}</h2></div><div class='card'><h3>YOUR FEES</h3><h2 style='color:#D90429'>UGX {fees}</h2></div><div class='card green'><h3>THEIR REVENUE</h3><h2>UGX {rev}</h2></div><div class='card black'><h3>ONLINE</h3><h2>{online}</h2></div><br><br><a class='btn btn-red' href='/super/suspend/{id}'>Suspend</a> <a class='btn btn-green' href='/super/activate/{id}'>Activate</a> <a class='btn btn-black' href='/super/reset/{id}'>Reset to 1234</a> <a class='btn btn-red' href='/super/delete/{id}' onclick=\"return confirm('Delete this owner?')\">Delete</a><br><br><a href='/super'>← Back to All Owners</a></div>",o)
@app.route('/super/suspend/<int:id>')
def super_suspend(id):
    if not is_super(me()): return redirect('/dashboard')
    d=db(); d.execute("UPDATE owners SET status='suspended' WHERE id=?", (id,)); d.commit(); return redirect(f'/super/view/{id}')
@app.route('/super/activate/<int:id>')
def super_activate(id):
    if not is_super(me()): return redirect('/dashboard')
    d=db(); d.execute("UPDATE owners SET status='active' WHERE id=?", (id,)); d.commit(); return redirect(f'/super/view/{id}')
@app.route('/super/reset/<int:id>')
def super_reset(id):
    if not is_super(me()): return redirect('/dashboard')
    d=db(); d.execute("UPDATE owners SET password=? WHERE id=?", (h("1234"),id)); d.commit(); return redirect(f'/super/view/{id}')
@app.route('/super/delete/<int:id>')
def super_delete(id):
    if not is_super(me()): return redirect('/dashboard')
    d=db()
    for tbl in ["vouchers","tenants","sessions","packages","transactions"]: d.execute(f"DELETE FROM {tbl} WHERE owner_id=?", (id,))
    d.execute("DELETE FROM owners WHERE id=?", (id,)); d.commit(); return redirect('/super')
@app.route('/super/vouchers')
def super_vouchers():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); q=request.args.get('q','')
    if q: vs=d.execute("SELECT v.*, ow.wifi_name, ow.name as owner_name FROM vouchers v JOIN owners ow ON v.owner_id=ow.id WHERE v.code LIKE ? OR ow.wifi_name LIKE ? OR ow.phone LIKE ? ORDER BY v.id DESC LIMIT 200", (f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
    else: vs=d.execute("SELECT v.*, ow.wifi_name, ow.name as owner_name FROM vouchers v JOIN owners ow ON v.owner_id=ow.id ORDER BY v.id DESC LIMIT 200").fetchall()
    c=f"<div class='box'><h2>🎟️ All Vouchers (Global)</h2><form><input name='q' value='{q}' placeholder='Search code / WiFi / phone'><button class='btn'>Search</button></form><table><tr><th>Code</th><th>Owner / WiFi</th><th>Package</th><th>Price</th><th>Type</th><th>Your Fee</th><th>Status</th><th>Date</th></tr>"
    for v in vs: c+=f"<tr><td><b>{v['code']}</b></td><td>{v['owner_name']}<br>{v['wifi_name']}</td><td>{v['package']}</td><td>{v['price']}</td><td>{v['type']}</td><td>{v['fee']}</td><td>{v['status']}</td><td>{v['created']}</td></tr>"
    return render(c+"</table></div>",o)
@app.route('/super/monitor')
def super_monitor():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); s=d.execute("SELECT s.*, ow.wifi_name FROM sessions s JOIN owners ow ON s.owner_id=ow.id WHERE s.online=1 ORDER BY s.id DESC").fetchall()
    c=f"<div class='box'><h2>📡 All Online Users - Global</h2><p>Online: <b>{len(s)}</b></p><table><tr><th>WiFi</th><th>Voucher</th><th>IP</th><th>Data</th><th>Started</th><th>Action</th></tr>"
    for x in s: c+=f"<tr><td>{x['wifi_name']}</td><td>{x['voucher_code']}</td><td>{x['user_ip']}</td><td>{x['data_used_mb']} MB</td><td>{x['started']}</td><td><a class='btn btn-red' href='/disconnect/{x['id']}'>Disconnect</a></td></tr>"
    return render(c+"</table></div>",o)
@app.route('/super/fees')
def super_fees():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); date=request.args.get('date','')
    if date: ts=d.execute("SELECT t.*, ow.wifi_name, ow.name as owner_name FROM transactions t JOIN owners ow ON t.owner_id=ow.id WHERE t.created LIKE ? ORDER BY t.id DESC", (date+'%',)).fetchall()
    else: ts=d.execute("SELECT t.*, ow.wifi_name, ow.name as owner_name FROM transactions t JOIN owners ow ON t.owner_id=ow.id ORDER BY t.id DESC LIMIT 200").fetchall()
    total=sum(t['fee'] for t in ts)
    c=f"<div class='box'><h2>💸 Fee Report</h2><form><input type='date' name='date' value='{date}'><button class='btn'>Filter by Date</button> <a class='btn btn-grey' href='/super/fees'>Clear</a></form><h2 style='color:#D90429'>Total Fees in view: UGX {total}</h2><table><tr><th>Date</th><th>Owner / WiFi</th><th>Description</th><th>Amount</th><th>Your Fee</th><th>Owner Gets</th></tr>"
    for t in ts: c+=f"<tr><td>{t['created']}</td><td>{t['owner_name']}<br>{t['wifi_name']}</td><td>{t['description']}</td><td>{t['amount']}</td><td><b>{t['fee']}</b></td><td>{t['net']}</td></tr>"
    return render(c+"</table></div>",o)
@app.route('/super/settings', methods=['GET','POST'])
def super_settings():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db()
    if request.method=='POST':
        d.execute("UPDATE settings SET momo_fee=?, paper_fee=? WHERE id=1", (request.form['momo_fee'], request.form['paper_fee'])); d.commit(); return redirect('/super/settings')
    s=get_settings()
    return render(f"<div class='box'><h2>⚙️ Settings - Your Fees</h2><form method='post'><label>MoMo Fee (UGX per voucher)</label><input name='momo_fee' type='number' value='{s['momo_fee']}' required><label>Paper Fee (UGX per voucher)</label><input name='paper_fee' type='number' value='{s['paper_fee']}' required><button class='btn'>Save Fees</button></form><p>New vouchers will use these fees automatically.</p></div>",o)

if __name__=='__main__':
    app.run(host='0.0.0.0', port=5000)
