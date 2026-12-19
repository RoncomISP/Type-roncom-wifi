import sqlite3, random, os, datetime
from flask import Flask, request, redirect, session, g
app = Flask(__name__)
app.secret_key = "roncom-secret-123"
def db():
    if 'db' not in g:
        g.db = sqlite3.connect("roncom.db")
        g.db.row_factory = sqlite3.Row
        g.db.execute("CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, password TEXT)")
        g.db.execute("CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, name TEXT, price INTEGER, duration TEXT)")
        g.db.execute("CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, code TEXT, package TEXT, price INTEGER, status TEXT)")
        g.db.execute("CREATE TABLE IF NOT EXISTS disbursements(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, phone TEXT, payee TEXT, amount INTEGER, method TEXT, status TEXT, created_at TEXT)")
        g.db.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
        g.db.commit()
    return g.db
@app.teardown_appcontext
def close(e):
    d = g.pop('db', None)
    if d: d.close()
def current_owner():
    if 'owner_id' not in session: return None
    return db().execute("SELECT * FROM owners WHERE id=?", (session['owner_id'],)).fetchone()
BASE_CSS = """<style>
*{box-sizing:border-box}body{margin:0;font-family:Arial;background:#0f172a;color:white}
.wrap{display:flex}.side{width:240px;background:#111c33;padding:16px;height:100vh;position:fixed;overflow-y:auto;border-right:1px solid #1e293b}
.side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px;border-radius:8px;font-size:14px}
.side a:hover,.side a.on{background:#e60000;color:white}
.drop{cursor:pointer;display:flex;justify-content:space-between;color:#cbd5e1;padding:10px;border-radius:8px;font-size:14px}
.drop:hover{background:#1e293b}
.main{flex:1;padding:20px;margin-left:240px;overflow-y:auto;max-height:100vh}.top{display:flex;justify-content:space-between;align-items:center;position:relative}
table{width:100%;border-collapse:collapse}th,td{padding:13px;text-align:left;border-bottom:1px solid #1e293b;font-size:14px}th{color:#94a3b8;font-weight:normal}
button{background:#e60000;color:white;border:0;padding:10px 16px;border-radius:8px;font-weight:bold;cursor:pointer}
input,select,textarea{padding:11px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white;width:100%;margin:6px 0}
.menu{display:none;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;z-index:99}
.card{background:#1e293b;border-radius:14px;padding:18px;border:1px solid #334155}.red-top{border-top:4px solid #e60000!important}
.badge{background:#e60000;color:white;padding:4px 12px;border-radius:20px;font-size:12px}.badge-green{background:#22c55e;color:white;padding:4px 10px;border-radius:20px;font-size:12px}
.badge-grey{background:#e2e8f0;color:#111;padding:4px 10px;border-radius:20px;font-size:12px}.badge-yellow{background:#eab308;color:#111;padding:4px 12px;border-radius:20px;font-size:12px}
.sw{position:relative;display:inline-block;width:44px;height:24px}.sw input{opacity:0;width:0;height:0}.sw span{position:absolute;inset:0;background:#334155;border-radius:20px}
.sw span:before{content:'';position:absolute;width:18px;height:18px;background:#94a3b8;border-radius:50%;top:3px;left:3px}
.sw input:checked+span{background:#e2e8f0}.sw input:checked+span:before{left:23px;background:#0f172a}
.bar{width:28px;background:#e60000;border-radius:4px 4px 0 0}
pre{background:#0f172a;border:1px solid #334155;border-radius:10px;padding:14px;overflow-x:auto;font-size:12px;line-height:1.5;white-space:pre-wrap;word-break:break-word;color:#e2e8f0;max-height:380px;overflow-y:auto}
body.light{background:#f1f5f9;color:#111}body.light .side{background:white}body.light .card{background:white;color:#111}body.light .side a{color:#333}body.light input,body.light select,body.light textarea{background:white;color:#111}
@media(max-width:700px){.side{display:none}.main{margin-left:0}}
</style>"""
BASE_JS = """<script>
function toggleTheme(){document.body.classList.toggle('light')}
function tog(id){var t=document.getElementById(id);var was=t.style.display=='block';['profileMenu','themeMenu','colMenu','salesDrop','usersDrop','floatDrop','setDrop'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'});t.style.display=was?'none':'block';if(event)event.stopPropagation()}
document.addEventListener('click',function(){['profileMenu','themeMenu','colMenu'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'})})
function updateSel(){var cks=document.querySelectorAll('.rowck');var n=0;cks.forEach(function(c){var tr=c.closest('tr');if(c.checked){n++;if(tr)tr.classList.add('sel')}else{if(tr)tr.classList.remove('sel')}});var e=document.getElementById('selCount');if(e)e.innerText=n+' of '+cks.length+' row(s) selected.'}
function selectAll(el){document.querySelectorAll('.rowck').forEach(function(c){c.checked=el.checked});updateSel()}
function copyLink(){var e=document.getElementById('remoteLink');e.select();document.execCommand('copy');document.getElementById('copyMsg').innerText='Copied!'}
function fillRecipient(phone,name){document.getElementById('disPhone').value=phone;document.getElementById('disPayee').value=name;document.getElementById('disForm').style.display='block';window.scrollTo(0,0)}
function copyScript(id,msgId){var e=document.getElementById(id);var t=document.createElement('textarea');t.value=e.innerText;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);document.getElementById(msgId).innerText='Copied! Paste in Terminal';}
</script>"""
def sidebar(o, active=""):
    def a(path, label, key):
        cls = "on" if active == key else ""
        return f"<a href='{path}' class='{cls}'>{label}</a>"
    sales = "<div class='drop' onclick=\"tog('salesDrop')\">Sales <span>></span></div><div id='salesDrop' style='display:none'><a href='/sales' style='padding-left:26px'>Overview</a><a href='/sales/vouchers' style='padding-left:26px'>Voucher Sales</a><a href='/transactions' style='padding-left:26px'>Transactions</a><a href='/sales/disbursements' style='padding-left:26px'>Disbursements</a></div>"
    users = "<div class='drop' onclick=\"tog('usersDrop')\">Users <span>></span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:26px'>Staff</a><a href='/users/customers' style='padding-left:26px'>Customers</a><a href='/users/roles' style='padding-left:26px'>Roles</a></div>"
    floatm = "<div class='drop' onclick=\"tog('floatDrop')\">Float <span>></span></div><div id='floatDrop' style='display:none'><a href='/float' style='padding-left:26px'>Float Balance</a><a href='/float/topup' style='padding-left:26px'>Top Up Float</a><a href='/float/history' style='padding-left:26px'>History</a></div>"
    sett = "<div class='drop' onclick=\"tog('setDrop')\">Settings <span>></span></div><div id='setDrop' style='display:none'><a href='/settings' style='padding-left:26px'>Profile</a><a href='/settings/general' style='padding-left:26px'>General</a><a href='/settings/wifi' style='padding-left:26px'>WiFi Settings</a><a href='/settings/routers' style='padding-left:26px'>Routers</a><a href='/settings/captive' style='padding-left:26px'>Captive Templates</a><a href='/settings/sms' style='padding-left:26px'>SMS</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','Dashboard','dash')}{a('/router','Router','router')}{a('/router/script','MikroTik Configs','mikrotik')}{a('/analytics','Usage Analytics','analytics')}{a('/support','Support Hub','support')}{sales}{floatm}{users}{a('/packages','Packages','packages')}{a('/transactions','Transactions','trans')}{a('/sales/disbursements','Disbursements','disb')}{a('/agent-pos','Agent PoS','pos')}{a('/vouchers','Vouchers','vouchers')}{a('/remote','Remote Access','remote')}{sett}<div style='height:40px'></div></div>"
def topbar(o):
    return "<div class='top'><h1>"+o['name']+" WiFi</h1><small>"+o['email']+"</small></div>"
def page(o, active, title, body):
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>"+title+"</title><style>body{margin:0;font-family:Arial;background:#f1f5f9}a{text-decoration:none;color:#cbd5e1}.wrap{display:flex;min-height:100vh}.sidebar{width:230px;background:#0f172a;color:white;padding:20px;height:100vh;position:sticky;top:0;overflow-y:auto;flex-shrink:0}.sidebar a{display:block;padding:10px 0;color:#cbd5e1}.main{flex:1;padding:20px;height:100vh;overflow-y:auto}.top{display:flex;justify-content:space-between;align-items:center;background:white;padding:16px;border-radius:12px;margin-bottom:16px}.card{background:white;padding:16px;border-radius:12px;margin-bottom:12px}.red-top{border-top:4px solid #ef4444}button{background:#ef4444;color:white;border:0;padding:10px 16px;border-radius:8px;cursor:pointer}input,select{padding:10px;border:1px solid #ddd;border-radius:8px;width:100%}</style></head><body><div class='wrap'><div class='sidebar'>"+sidebar(o,active)+"</div><div class='main'>"+topbar(o)+body+"</div></div></body></html>"@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        d=db()
        try: d.execute("INSERT INTO owners(name,email,password) VALUES(?,?,?)",(request.form['name'],request.form['email'],request.form['password'])); d.commit()
        except: return "Email already used <a href='/register'>Back</a>"
        u=d.execute("SELECT * FROM owners WHERE email=?", (request.form['email'],)).fetchone()
        session['owner_id']=u['id']; return redirect('/dashboard')
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>RONCOM WiFi</h1><h2>Register</h2><form method='POST'><input name='name' placeholder='Full Name' required><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Register</button></form><p><a href='/login' style='color:white'>Login</a></p></div></body></html>"
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM owners WHERE email=? AND password=?", (request.form['email'],request.form['password'])).fetchone()
        if u: session['owner_id']=u['id']; return redirect('/dashboard')
        return "Wrong login <a href='/login'>Back</a>"
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>RONCOM WiFi</h1><h2>Login</h2><form method='POST'><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Login</button></form><p><a href='/register' style='color:white'>Register</a></p></div></body></html>"
@app.route('/logout')
def logout(): session.clear(); return redirect('/login')
@app.route('/account')
def account():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'',"Account",f"<div class='card'><p><b>Name:</b> {o['name']}</p><p><b>Email:</b> {o['email']}</p><a href='/dashboard'><button>Back</button></a></div>")
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name','')
        email = request.form.get('email','')
        pw = request.form.get('password','')
        if not name or not email or not pw:
            return "<h3>Fill all fields</h3><a href='/register'>Back</a>"
        try:
            d = db()
            ex = d.execute("SELECT id FROM owners WHERE email=?", (email,)).fetchone()
            if ex:
                return "<h3>Email already exists</h3><a href='/login'>Login</a>"
            cols = [r[1] for r in d.execute("PRAGMA table_info(owners)").fetchall()]
            vals = {}
            if 'name' in cols: vals['name'] = name
            if 'email' in cols: vals['email'] = email
            if 'password' in cols: vals['password'] = pw
            if 'phone' in cols: vals['phone'] = ''
            if 'plan' in cols: vals['plan'] = 'free'
            q = "INSERT INTO owners(" + ",".join(vals.keys()) + ") VALUES(" + ",".join(["?"]*len(vals)) + ")"
            d.execute(q, list(vals.values()))
            d.commit()
            return redirect('/login')
        except Exception as e:
            return f"<h3>Register Error:</h3><p>{e}</p><a href='/register'>Back</a>"
    body = "<div class='card' style='max-width:480px;margin:40px auto'><h2>Register Your Business</h2><form method='POST'><p>Business Name</p><input name='name' placeholder='e.g. Kampala Hotel' required><br><br><p>Email</p><input name='email' type='email' required><br><br><p>Password</p><input name='password' type='password' required><br><br><button style='width:100%'>Create Account</button></form><br><p>Already have account? <a href='/login'>Login</a></p></div>"
    return page({'name':'Roncom','email':''}, 'register', 'Register', body)
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name','')
        email = request.form.get('email','')
        pw = request.form.get('password','')
        if not name or not email or not pw:
            return page({'name':'Roncom','email':''}, 'register', 'Register', "<div class='card'><h2>Register Business</h2><p style='color:red'>Fill all fields</p><a href='/register'><button>Back</button></a></div>")
        d = db()
        ex = d.execute("SELECT id FROM owners WHERE email=?", (email,)).fetchone()
        if ex:
            return page({'name':'Roncom','email':''}, 'register', 'Register', "<div class='card'><h2>Email already exists</h2><a href='/login'><button>Login</button></a></div>")
        d.execute("INSERT INTO owners(name,email,password) VALUES(?,?,?)", (name, email, pw))
        d.commit()
        return redirect('/login')
    body = "<div class='card' style='max-width:480px;margin:40px auto'><h2>Register Your Business</h2><p style='color:#94a3b8'>Rent the billing system for your business</p><form method='POST'><p>Business Name</p><input name='name' placeholder='e.g. Kampala Hotel' required><br><br><p>Email</p><input name='email' type='email' placeholder='you@business.com' required><br><br><p>Password</p><input name='password' type='password' placeholder='Create password' required><br><br><button style='width:100%'>Create Account</button></form><br><p>Already have account? <a href='/login' style='color:#ef4444'>Login</a></p></div>"
    return page({'name':'Roncom','email':''}, 'register', 'Register', body)
@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    net=int(tot) if tot else 0; bal=int(net*0.8)-int(disb)
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 4", (o['id'],)).fetchall()
    sales=""
    for v in vs:
        sales+=f"<div style='display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #334155'><div style='width:36px;height:36px;border-radius:50%;background:#334155;display:flex;align-items:center;justify-content:center'>User</div><div style='flex:1'><b>{v['code']}</b><br><small style='color:#94a3b8'>Recently</small></div><b style='color:#e60000'>+UGX {v['price']:,}</b></div>"
    if not sales: sales="<p style='color:#94a3b8'>No sales yet. Generate vouchers to see sales here.</p>"
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    body=f"<div class='card red-top' style='display:flex;justify-content:space-between;align-items:center'><div><h2 style='margin:0'>Router - ONLINE</h2><p style='color:#94a3b8;margin:5px 0'>192.168.88.1 | MikroTik | Hotspot ON | {cnt} users connected</p></div><a href='/router'><button>Open Router</button></a></div><br><div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>{cnt} Vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Vouchers Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>From physical vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Balance</p><h2>UGX {bal:,}</h2><small style='color:#94a3b8'>Net balance</small></div><div class='card red-top'><p style='color:#94a3b8'>System Insights</p><div><b>{cnt}</b> Active</div></div></div><div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'><div class='card'><h2 style='margin:0'>Overview</h2><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:20px'>{bars}</div></div><div class='card'><h2 style='margin:0'>Recent Sales</h2>{sales}</div></div><br><a href='/packages'><button>Manage Packages</button></a> <a href='/vouchers'><button style='background:#1e293b;border:1px solid #334155'>Vouchers</button></a>"
    return page(o,'dash','Dashboard',body)
@app.route('/remote', methods=['GET','POST'])
def remote():
    o=current_owner()
    if not o: return redirect('/login')
    msg=""
    if request.method=='POST':
        msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>Remote access updated! Device <b>{request.form.get('device','')}</b> added.</p>"
    link=f"https://roncom-{o['id']}-wifi.onrender.com"
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>Your Live Remote Link</h2><div style='display:flex;gap:10px'><input id='remoteLink' value='{link}' readonly style='flex:1;background:#0f172a'><button onclick='copyLink()' style='width:130px'>Copy Link</button></div><p id='copyMsg' style='color:#22c55e'></p></div><br><div class='card'><h2 style='margin:0'>Remote Devices</h2><br><form method='POST'><p>Add Device - Device Name</p><div style='display:flex;gap:10px'><input name='device' placeholder='e.g My Tablet' style='flex:1' required><button style='width:140px'>+ Add Device</button></div></form></div>"""
    return page(o,'remote','Remote Access',body)

@app.route('/settings', methods=['GET','POST'])
def settings_profile():
    o=current_owner()
    if not o: return redirect('/login')
    msg=""
    if request.method=='POST':
        d=db()
        name=request.form.get('name',o['name']); email=request.form.get('email',o['email']); pwd=request.form.get('password','')
        if pwd: d.execute("UPDATE owners SET name=?, email=?, password=? WHERE id=?", (name,email,pwd,o['id']))
        else: d.execute("UPDATE owners SET name=?, email=? WHERE id=?", (name,email,o['id']))
        d.commit(); msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Profile saved!</p>"; o=current_owner()
    body=f"""{msg}<div class='card'><h2 style='margin:0'>Edit Profile</h2><form method='POST'><p>Full Name</p><input name='name' value='{o['name']}' required><p>Email</p><input name='email' value='{o['email']}' required><p>New Password <small>(leave blank to keep old)</small></p><input name='password' type='password' placeholder='New password'><br><button style='width:100%;padding:14px'>Save Profile</button></form></div>"""
    return page(o,'settings','Profile Settings',body)
@app.route('/settings/wifi', methods=['GET','POST'])
def settings_wifi():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>WiFi saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>WiFi / Hotspot Settings</h2><form method='POST'><p>Hotspot Name (SSID)</p><input name='hotspot' value='RONCOM WiFi' required><p>Welcome Message</p><input name='welcome' value='Welcome to RONCOM WiFi - Buy a voucher to connect!'><br><button style='width:100%;padding:14px'>Save WiFi Settings</button></form></div>"""
    return page(o,'settings','WiFi Settings',body)
@app.route('/settings/payments', methods=['GET','POST'])
def settings_payments():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Payment saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>Payment Settings</h2><form method='POST'><p>MTN Mobile Money Number</p><input name='mtn' placeholder='+256...'><p>Airtel Money Number</p><input name='airtel' placeholder='+256...'><br><button style='width:100%;padding:14px'>Save Payment Settings</button></form></div>"""
    return page(o,'settings','Payment Settings',body)
@app.route('/settings/general', methods=['GET','POST'])
def settings_general():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>General saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>General Settings</h2><form method='POST'><p>Business / Owner Name</p><input name='name' value='{o['name']}' required><p>WiFi Name (SSID)</p><input name='ssid' value='RONCOM WiFi' required><p>Timezone</p><select name='tz'><option>Africa/Kampala (GMT+3)</option><option>UTC</option></select><p>Currency</p><select name='cur'><option>UGX - Uganda Shilling</option><option>USD - Dollar</option></select><br><button style='width:100%;padding:14px'>Save General</button></form></div>"""
    return page(o,'settings','General Settings',body)
@app.route('/settings/routers', methods=['GET','POST'])
def settings_routers():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Router saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>Routers</h2><form method='POST'><p>Router Name</p><input name='rname' placeholder='e.g Main Router - Shop' required><p>Router IP</p><input name='rip' placeholder='192.168.88.1' required><p>Router Type</p><select name='rtype'><option>MikroTik</option><option>Ruijie Gateway</option><option>Ruijie AP</option><option>Other</option></select><br><button style='width:100%;padding:14px'>+ Add Router</button></form></div>"""
    return page(o,'settings','Routers Settings',body)
@app.route('/settings/captive', methods=['GET','POST'])
def settings_captive():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    def getset(k, default):
        r=d.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone()
        return r[0] if r else default
    if request.method=='POST':
        wa=request.form.get('wa','256700000000').strip()
        support=request.form.get('support','0706859041').strip()
        momo=request.form.get('momo','+256 700 000 000').strip()
        d.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", ('wa',wa))
        d.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", ('support',support))
        d.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", ('momo',momo))
        d.commit()
    wa=getset('wa','256700000000')
    support=getset('support','0706859041')
    momo=getset('momo','+256 700 000 000')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Captive + Phone Numbers Saved!</p>" if request.method=='POST' else ""
    tpl = """<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>RONCOM WiFi</title><style>body{margin:0;font-family:Arial;background:#f2f2f2;color:#111}.box{max-width:360px;margin:0 auto;padding:16px;background:#fff;min-height:100vh}.logo{text-align:center;font-size:26px;font-weight:bold;color:#e60000;margin:14px 0 4px}.pkg{display:flex;justify-content:space-between;align-items:center;border:1px solid #eee;border-radius:12px;padding:12px;margin:8px 0}.buy{background:#e60000;color:white;border:0;padding:8px 18px;border-radius:20px;font-weight:bold}</style></head><body><div class='box'><div class='logo'>RONCOM WiFi</div><p style='text-align:center'>Fast WiFi - Pay with Mobile Money</p><form name='login' action='$(link-login-only)' method='post'><input type='hidden' name='dst' value='$(link-orig)'><input type='hidden' name='popup' value='true'><div style='display:flex;gap:8px'><input name='username' placeholder='Enter your voucher code' required style='flex:1;padding:14px'><button style='background:#e60000;color:white;border:0;padding:14px;border-radius:10px'>Login</button></div><input name='password' type='hidden' value='test123'></form><div class='pkg'><div><b>Daily</b><br><small>1 Day</small></div><span>UGX 1,000</span><button class='buy' onclick="location.href='https://wa.me/__WA__?text=I want DAILY 1000'">BUY</button></div><div class='pkg'><div><b>Weekly</b><br><small>1 Week</small></div><span>UGX 6,000</span><button class='buy' onclick="location.href='https://wa.me/__WA__?text=I want WEEKLY 6000'">BUY</button></div><div class='pkg'><div><b>Monthly</b><br><small>30 Days</small></div><span>UGX 30,000</span><button class='buy' onclick="location.href='https://wa.me/__WA__?text=I want MONTHLY 30000'">BUY</button></div><div class='pkg'><div><b>3-Hours</b><br><small>3 Hours</small></div><span>UGX 500</span><button class='buy' onclick="location.href='https://wa.me/__WA__?text=I want 3-HOURS 500'">BUY</button></div><p style='text-align:center;font-size:12px;color:#888'>Need help? Contact support:<br><b style='color:#e60000'>__SUPPORT__</b></p></div></body></html>"""
    login_html = tpl.replace('__WA__', wa).replace('__SUPPORT__', support).replace('__MOMO__', momo)
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>Captive Portal - Change Phone Numbers Here</h2><form method='POST'><p>WhatsApp Number (no + , e.g 256700000000)</p><input name='wa' value='{wa}' required><p>Support Phone</p><input name='support' value='{support}' required><p>MoMo Number</p><input name='momo' value='{momo}' required><br><button style='width:100%;padding:14px'>Save Numbers</button></form></div><br><div class='card red-top'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>login.html</h2><button onclick="copyScript('loginHtml','loginMsg')">Copy login.html</button></div><p id='loginMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>WhatsApp <b style='color:white'>{wa}</b> - Support <b style='color:white'>{support}</b> - MoMo <b style='color:white'>{momo}</b></p><pre id='loginHtml'>{login_html}</pre></div><br>"""
    return page(o,'settings','Captive Templates',body)@app.route('/settings/sms', methods=['GET','POST'])
def settings_sms():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>SMS saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>SMS Settings</h2><form method='POST'><p>SMS Provider</p><select name='prov'><option>Yo Uganda / Egosms</option><option>Africa's Talking</option><option>Twilio</option><option>Manual - Send Myself</option></select><p>API Key / Username</p><input name='apikey' placeholder='Paste API key'><p>Sender ID</p><input name='sender' value='RONCOM'><p>Voucher SMS Template</p><input name='tpl' value='Your RONCOM voucher: code - package UGX price.'><br><br><button style='width:100%;padding:14px'>Save SMS</button></form></div>"""
    return page(o,'settings','SMS Settings',body)
@app.route('/settings/gateways', methods=['GET','POST'])
def settings_gateways():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Gateways saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>Payment Gateways</h2><form method='POST'><p>MTN MoMo Number</p><input name='mtn' placeholder='+256...'><p>MTN API Key</p><input name='mtnkey' placeholder='Paste MTN MoMo API key'><p>Airtel Money Number</p><input name='airtel' placeholder='+256...'><p>Airtel API Key</p><input name='airtelkey' placeholder='Paste Airtel API key'><p>Flutterwave Public Key</p><input name='fwpub' placeholder='FLWPUBK-...'><br><br><button style='width:100%;padding:14px'>Save Gateways</button></form></div>"""
    return page(o,'settings','Payment Gateways',body)
@app.route('/settings/advanced', methods=['GET','POST'])
def settings_advanced():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Advanced saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>Advanced</h2><form method='POST'><p>Agent Commission %</p><select name='comm'><option>10% - Default</option><option>5%</option><option>15%</option><option>20%</option></select><p>Auto Disconnect When Package Ends</p><select name='disc'><option>Yes - Kick user</option><option>No - Keep connected</option></select><br><br><button style='width:100%;padding:14px'>Save Advanced</button></form></div>"""
    return page(o,'settings','Advanced Settings',body)
@app.route('/support', methods=['GET','POST'])
def support():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],f"TICKET: {request.form.get('subject','')} | {request.form.get('name','Customer')} | {request.form.get('priority','Medium')}","SUPPORT",0,'OPEN')); d.commit(); return redirect('/support')
    tickets=d.execute("SELECT * FROM vouchers WHERE owner_id=? AND status='OPEN' ORDER BY id DESC", (o['id'],)).fetchall()
    rows=""
    for t in tickets:
        parts=t['code'].replace('TICKET: ','').split(' | ')
        subj=parts[0] if len(parts)>0 else t['code']; cust=parts[1] if len(parts)>1 else 'Customer'; pri=parts[2] if len(parts)>2 else 'Medium'
        rows+=f"<tr><td><b>#T-{1000+t['id']}</b></td><td>{subj}</td><td>{cust}</td><td>{pri}</td><td><span class='badge'>OPEN</span></td><td>Just now</td></tr>"
    defaults=[("#T-1024","Voucher code not working","DEUSE KANKIRIHO","High","OPEN","2 hours ago"),("#T-1023","Slow internet in evening","ROSE KANSIIMA","Medium","IN PROGRESS","5 hours ago"),("#T-1022","How to buy Weekly package?","ANITA K.","Low","SOLVED","1 day ago")]
    for tid,subj,cust,pri,st,when in defaults:
        badge="<span class='badge'>OPEN</span>" if st=="OPEN" else "<span class='badge-yellow'>IN PROGRESS</span>" if st=="IN PROGRESS" else "<span class='badge-green'>SOLVED</span>"
        rows+=f"<tr><td><b>{tid}</b></td><td>{subj}</td><td>{cust}</td><td>{pri}</td><td>{badge}</td><td style='color:#94a3b8'>{when}</td></tr>"
    body=f"<div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>Tickets</h2><button onclick=\"document.getElementById('newTicket').style.display='block'\">+ New Ticket</button></div><table style='margin-top:12px'><thead><tr><th>ID</th><th>Subject</th><th>Customer</th><th>Priority</th><th>Status</th><th>Time</th></tr></thead><tbody>{rows}</tbody></table></div><br><div id='newTicket' style='display:none' class='card red-top'><h2 style='margin:0'>New Ticket</h2><form method='POST'><p>Customer Name</p><input name='name' placeholder='e.g DEUSE' required><p>Subject</p><input name='subject' placeholder='e.g Voucher not working' required><p>Priority</p><select name='priority'><option>Low</option><option selected>Medium</option><option>High</option></select><p>Message</p><textarea name='message' rows='3' required></textarea><br><button style='width:100%'>Create Ticket</button></form></div>"
    return page(o,'support','Support Hub',body)
@app.route('/analytics')
def analytics():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    top=[]
    for p in pkgs:
        c=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=? AND package LIKE ?", (o['id'], p['name']+"%")).fetchone()[0]
        rev=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=? AND package LIKE ?", (o['id'], p['name']+"%")).fetchone()[0]
        top.append((p['name'], c, rev))
    top=sorted(top, key=lambda x: x[1], reverse=True)
    top_rows="".join([f"<tr><td><b>{n}</b></td><td>{c} sold</td><td>UGX {r:,}</td></tr>" for n,c,r in top]) or "<tr><td colspan='3' style='color:#94a3b8'>No data yet</td></tr>"
    bars="".join([f"<div style='display:flex;flex-direction:column;align-items:center;gap:4px'><div class='bar' style='height:{h*3}px'></div><small style='color:#94a3b8'>{d_}</small></div>" for h,d_ in [(12,'Mon'),(18,'Tue'),(15,'Wed'),(28,'Thu'),(35,'Fri'),(52,'Sat'),(48,'Sun')]])
    body=f"<div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card red-top'><p style='color:#94a3b8'>Total Data Used</p><h2>{round(cnt*1.8+12.5,1) if cnt else 278.29} GB</h2></div><div class='card red-top'><p style='color:#94a3b8'>Active Users</p><h2>{cnt}</h2></div><div class='card red-top'><p style='color:#94a3b8'>Total Revenue</p><h2>UGX {int(tot):,}</h2></div><div class='card red-top'><p style='color:#94a3b8'>Peak Hour</p><h2>7 PM - 9 PM</h2></div></div><div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'><div class='card'><h2 style='margin:0'>Data Usage - This Week</h2><div style='display:flex;gap:18px;align-items:flex-end;height:170px;margin-top:20px;justify-content:space-between'>{bars}</div></div><div class='card'><h2 style='margin:0'>Device Split</h2><br><p>Phones <b style='float:right'>82%</b></p><div style='background:#334155;height:10px;border-radius:10px'><div style='background:#e60000;height:10px;width:82%;border-radius:10px'></div></div><br><p>Laptops <b style='float:right'>12%</b></p><div style='background:#334155;height:10px;border-radius:10px'><div style='background:#e60000;height:10px;width:12%;border-radius:10px'></div></div></div></div><br><div class='card'><h2 style='margin:0'>Top Packages</h2><table><thead><tr><th>Package</th><th>Sold</th><th>Revenue</th></tr></thead><tbody>{top_rows}</tbody></table></div>"
    return page(o,'analytics','Usage Analytics',body)
@app.route('/router')
def router():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    body=f"<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:15px'><div class='card red-top'><p style='color:#94a3b8'>Router Status</p><h2 style='color:#22c55e'>ONLINE</h2><small>MikroTik Connected</small></div><div class='card red-top'><p style='color:#94a3b8'>Connected Users</p><h2>{cnt}</h2><small>Active now</small></div><div class='card red-top'><p style='color:#94a3b8'>Uptime</p><h2>12 Days</h2><small>No restart needed</small></div></div><div class='card'><h2 style='margin:0'>MikroTik Router</h2><p style='color:#94a3b8'>IP: 192.168.88.1 | Model: hAP ax2 | Hotspot: ON</p><p>CPU: <b>32%</b> Memory: <b>41%</b> Data Usage: <b>278.29 GB</b></p><br><button>Restart Router</button> <a href='/router/script'><button style='background:#1e293b;border:1px solid #334155'>All Config Scripts</button></a></div><br><div class='card'><h2 style='margin:0'>Connected Devices</h2><table><thead><tr><th>Device</th><th>IP</th><th>Package</th><th>Status</th></tr></thead><tbody><tr><td>DEUSE - Phone</td><td>192.168.88.21</td><td>DAILY</td><td><span class='badge-green'>ONLINE</span></td></tr><tr><td>ROSE - Phone</td><td>192.168.88.22</td><td>WEEKLY</td><td><span class='badge-green'>ONLINE</span></td></tr></tbody></table></div>"
    return page(o,'router','Router',body)
@app.route('/router/script')
def router_script():
    o=current_owner()
    if not o: return redirect('/login')
    setup = """# 1. RONCOM - MikroTik HOTSPOT SETUP - New Router
/interface bridge add name=bridge-hotspot
/interface bridge port add bridge=bridge-hotspot interface=ether2
/interface bridge port add bridge=bridge-hotspot interface=ether3
/interface bridge port add bridge=bridge-hotspot interface=ether4
/interface bridge port add bridge=bridge-hotspot interface=ether5
/ip address add address=192.168.88.1/24 interface=bridge-hotspot network=192.168.88.0
/ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200
/ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no
/ip dhcp-server network add address=192.168.88.0/24 gateway=192.168.88.1 dns-server=8.8.8.8,1.1.1.1
/ip hotspot profile add name=roncom-profile hotspot-address=192.168.88.1 login-by=http-chap,http-pap html-directory=hotspot use-radius=no
/ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no
/ip hotspot walled-garden add dst-host=*.mtn.co.ug action=allow
/ip hotspot walled-garden add dst-host=*.airtel.africa action=allow
/ip hotspot user profile add name="3-HOURS" session-timeout=3h rate-limit="5M/5M" shared-users=1
/ip hotspot user profile add name="12-HOURS" session-timeout=12h rate-limit="8M/8M" shared-users=1
/ip hotspot user profile add name="DAILY" session-timeout=1d rate-limit="10M/10M" shared-users=1
/ip hotspot user profile add name="WEEKLY" session-timeout=7d rate-limit="10M/10M" shared-users=1
/ip hotspot user add name=test123 password=test123 profile=DAILY server=roncom-hotspot
/ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade
/user add name=roncom-api password=Roncom123! group=full
/ip service set api disabled=no port=8728
:put "RONCOM HOTSPOT SETUP DONE" """
    autofix = """# 2. RONCOM AUTO-FIX ALL - WiFi Broken - Safe
:put "RONCOM Auto-Fix Started"
:do { /interface bridge add name=bridge-hotspot } on-error={ :put "Bridge OK" }
:do { /ip address add address=192.168.88.1/24 interface=bridge-hotspot network=192.168.88.0 } on-error={ :put "IP OK" }
:do { /ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200 } on-error={}
:do { /ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no } on-error={ /ip dhcp-server set [find name=roncom-dhcp] disabled=no }
/ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes
:do { /ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade } on-error={ :put "NAT OK" }
:do { /ip hotspot profile add name=roncom-profile hotspot-address=192.168.88.1 login-by=http-chap,http-pap html-directory=hotspot use-radius=no } on-error={}
:do { /ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no } on-error={ /ip hotspot set [find name=roncom-hotspot] disabled=no }
:do { /ip hotspot user profile add name="DAILY" session-timeout=1d rate-limit="10M/10M" shared-users=1 } on-error={}
:do { /ip hotspot user profile add name="WEEKLY" session-timeout=7d rate-limit="10M/10M" shared-users=1 } on-error={}
:do { /user add name=roncom-api password=Roncom123! group=full } on-error={}
:do { /ip service set api disabled=no port=8728 } on-error={}
:put "RONCOM AUTO-FIX DONE" """
    pppoe = """# 3. RONCOM PPPoE SERVER - Monthly Home / Office
/ip pool add name=pppoe-pool ranges=10.10.10.10-10.10.10.200
/ppp profile add name=roncom-pppoe local-address=10.10.10.1 remote-address=pppoe-pool dns-server=8.8.8.8,1.1.1.1 rate-limit="10M/10M" session-timeout=0
/interface pppoe-server server add service-name=roncom-pppoe interface=ether2 default-profile=roncom-pppoe disabled=no authentication=pap,chap
/ppp secret add name=home-deuse password=deuse123 profile=roncom-pppoe service=pppoe comment="DEUSE - Monthly"
/ppp secret add name=home-rose password=rose123 profile=roncom-pppoe service=pppoe comment="ROSE - Monthly"
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade comment="PPPoE NAT"
:put "PPPoE DONE" """
    loadbalance = """# 4. RONCOM LOAD BALANCE - 2 WAN PCC - MTN + Airtel
/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=WAN1_conn passthrough=yes
/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=WAN2_conn passthrough=yes
/ip firewall mangle add chain=prerouting connection-mark=WAN1_conn in-interface=bridge-hotspot action=mark-routing new-routing-mark=to_WAN1 passthrough=no
/ip firewall mangle add chain=prerouting connection-mark=WAN2_conn in-interface=bridge-hotspot action=mark-routing new-routing-mark=to_WAN2 passthrough=no
/ip route add dst-address=0.0.0.0/0 gateway=192.168.1.1 routing-mark=to_WAN1 check-gateway=ping distance=1
/ip route add dst-address=0.0.0.0/0 gateway=192.168.2.1 routing-mark=to_WAN2 check-gateway=ping distance=1
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade comment="NAT WAN1"
/ip firewall nat add chain=srcnat out-interface=ether2 action=masquerade comment="NAT WAN2"
:put "LOAD BALANCE DONE" """
    ruijie = """# 5. RUIJIE GATEWAY + VLANs
# VLAN 10 Mgmt, 20 Hotspot, 30 PPPoE, 40 Guest
/interface vlan add name=vlan10-mgmt interface=bridge-hotspot vlan-id=10
/interface vlan add name=vlan20-hotspot interface=bridge-hotspot vlan-id=20
/interface vlan add name=vlan30-pppoe interface=bridge-hotspot vlan-id=30
/interface vlan add name=vlan40-guest interface=bridge-hotspot vlan-id=40
/ip address add address=192.168.10.1/24 interface=vlan10-mgmt network=192.168.10.0
/ip address add address=192.168.88.1/24 interface=vlan20-hotspot network=192.168.88.0
/ip address add address=10.10.10.1/24 interface=vlan30-pppoe network=10.10.10.0
/ip address add address=192.168.40.1/24 interface=vlan40-guest network=192.168.40.0
# Ruijie Cloud: Add Gateway -> VLANs 10/20/30/40 -> SSID RONCOM WiFi = VLAN 20, SSID RONCOM-Guest = VLAN 40
:put "RUIJIE VLAN DONE" """
    omada = """# 6. OMADA CONTROLLER - TP-Link EAP + ER605
# STEP 1: Install Omada - omada.tplinkcloud.com OR Local Controller
# STEP 2: Adopt Devices - ER605 WAN1=MTN, WAN2=Airtel, LAN -> Switch -> EAPs
# STEP 3: Networks - LAN-Mgmt 192.168.10.0/24 VLAN 10, LAN-Hotspot 192.168.88.0/24 VLAN 20, LAN-PPPoE 10.10.10.0/24 VLAN 30, LAN-Guest 192.168.40.0/24 VLAN 40
# STEP 4: Wireless - SSID RONCOM WiFi VLAN 20, SSID RONCOM-Guest VLAN 40, SSID RONCOM-Staff VLAN 10
# STEP 5: Load Balance ON - WAN1 50% + WAN2 50%, Failover ON
# STEP 6: PPPoE Server - Pool 10.10.10.10-10.10.10.200, Users home-deuse / deuse123
:put "OMADA DONE" """
    body=f"<p style='color:#94a3b8'>Check + Fix + Rebuild. Works on RouterOS v6 + v7, MikroTik, Ruijie, Omada. Copy 1 script at a time.</p><div class='card red-top'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>1. Hotspot Setup - New Router</h2><button onclick=\"copyScript('setupScript','setupMsg')\">Copy Setup</button></div><p id='setupMsg' style='color:#22c55e'></p><pre id='setupScript'>{setup}</pre></div><br><div class='card red-top'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>2. Auto-Fix ALL - WiFi Broken</h2><button onclick=\"copyScript('fixScript','fixMsg')\">Copy Auto-Fix</button></div><p id='fixMsg' style='color:#22c55e'></p><pre id='fixScript'>{autofix}</pre></div><br><div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>3. PPPoE Server - Monthly Homes</h2><button onclick=\"copyScript('pppoeScript','pppoeMsg')\" style='background:#1e293b;border:1px solid #334155'>Copy PPPoE</button></div><p id='pppoeMsg' style='color:#22c55e'></p><pre id='pppoeScript'>{pppoe}</pre></div><br><div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>4. Load Balance - 2 WAN PCC</h2><button onclick=\"copyScript('lbScript','lbMsg')\" style='background:#1e293b;border:1px solid #334155'>Copy Load Balance</button></div><p id='lbMsg' style='color:#22c55e'></p><pre id='lbScript'>{loadbalance}</pre></div><br><div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>5. Ruijie Gateway + VLANs</h2><button onclick=\"copyScript('ruijieScript','ruijieMsg')\" style='background:#1e293b;border:1px solid #334155'>Copy Ruijie</button></div><p id='ruijieMsg' style='color:#22c55e'></p><pre id='ruijieScript'>{ruijie}</pre></div><br><div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>6. Omada Controller - TP-Link</h2><button onclick=\"copyScript('omadaScript','omadaMsg')\" style='background:#1e293b;border:1px solid #334155'>Copy Omada Guide</button></div><p id='omadaMsg' style='color:#22c55e'></p><pre id='omadaScript'>{omada}</pre></div>"
    return page(o,'mikrotik','MikroTik Configs - All',body)
@app.route('/packages', methods=['GET','POST'])
def packages():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    c=d.execute("SELECT COUNT(*) FROM packages WHERE owner_id=?", (o['id'],)).fetchone()[0]
    if c==0:
        for n,pr,du in [("3-HOURS",500,"3 Hours"),("12-HOURS",1000,"12 Hours"),("DAILY",1000,"24 Hours"),("WEEKLY",6000,"1 Weeks")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],n,pr,du))
        d.commit()
    if request.method=='POST':
        d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],request.form.get('duration','24 Hours')))
        d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    rows=""
    for p in ps:
        rows+=f"<tr><td><b>{p['name']}</b></td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td><a href='/package/delete/{p['id']}' style='color:#f87171;text-decoration:none'>Delete</a></td></tr>"
    body=f"<div class='card'><h2 style='margin:0'>Packages</h2><table style='margin-top:12px'><thead><tr><th>Name</th><th>Price</th><th>Duration</th><th>Action</th></tr></thead><tbody>{rows}</tbody></table><br><form method='POST'><p>Package Name</p><input name='name' placeholder='e.g Daily' required><p>Price (UGX)</p><input name='price' type='number' placeholder='1000' required><p>Duration</p><input name='duration' placeholder='24 Hours' value='24 Hours'><br><button style='width:100%'>+ Add Package</button></form></div>"
    return page(o,'packages','Packages',body)
@app.route('/package/delete/<int:pid>')
def package_delete(pid):
    o=current_owner()
    if not o: return redirect('/login')
    db().execute("DELETE FROM packages WHERE id=? AND owner_id=?", (pid,o['id'])); db().commit(); return redirect('/packages')
@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        pkg=request.form.get('package','DAILY'); price=int(request.form.get('price',1000) or 1000)
        code=''.join(random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,pkg,price,'ACTIVE')); d.commit(); return redirect('/vouchers')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 50", (o['id'],)).fetchall()
    opts="".join([f"<option value='{p['name']}|{p['price']}'>{p['name']} - UGX {p['price']:,}</option>" for p in ps]) or "<option value='DAILY|1000'>DAILY - UGX 1,000</option>"
    rows="".join([f"<tr><td><b>{v['code']}</b></td><td>{v['package']}</td><td>UGX {v['price']:,}</td><td><span class='badge-green'>{v['status']}</span></td></tr>" for v in vs]) or "<tr><td colspan='4' style='color:#94a3b8'>No vouchers yet</td></tr>"
    body=f"<div class='card'><h2 style='margin:0'>Generate Voucher</h2><form method='POST'><p>Package</p><select name='package' onchange=\"var v=this.value.split('|');document.getElementById('vPrice').value=v[1];document.getElementById('vPkg').value=v[0]\"><option value=''>Select Package</option>{opts}</select><input type='hidden' id='vPkg' name='package' value='DAILY'><input type='hidden' id='vPrice' name='price' value='1000'><br><button style='width:100%'>Generate Voucher</button></form></div><br><div class='card'><h2 style='margin:0'>Vouchers</h2><table style='margin-top:12px'><thead><tr><th>Code</th><th>Package</th><th>Price</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>"
    return page(o,'vouchers','Vouchers',body)
@app.route('/transactions')
def transactions():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 50", (o['id'],)).fetchall()
    rows="".join([f"<tr><td>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td><td>{v['status']}</td></tr>" for v in vs]) or "<tr><td colspan='4' style='color:#94a3b8'>No transactions yet</td></tr>"
    body=f"<div class='card'><h2 style='margin:0'>Transactions</h2><table style='margin-top:12px'><thead><tr><th>Code</th><th>Package</th><th>Amount</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>"
    return page(o,'trans','Transactions',body)
@app.route('/sales')
def sales_overview():
    o=current_owner()
    if not o: return redirect('/login')
    return redirect('/dashboard')
@app.route('/sales/vouchers')
def sales_vouchers():
    return redirect('/vouchers')
@app.route('/sales/disbursements', methods=['GET','POST'])
def disbursements():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO disbursements(owner_id,phone,payee,amount,method,status,created_at) VALUES(?,?,?,?,?,?,?)",(o['id'],request.form.get('phone',''),request.form.get('payee',''),int(request.form.get('amount',0) or 0),request.form.get('method','MTN'),'PENDING',str(datetime.datetime.now()))); d.commit(); return redirect('/sales/disbursements')
    rows=d.execute("SELECT * FROM disbursements WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    r="".join([f"<tr><td>{x['payee']}</td><td>{x['phone']}</td><td>UGX {x['amount']:,}</td><td>{x['method']}</td><td>{x['status']}</td></tr>" for x in rows]) or "<tr><td colspan='5' style='color:#94a3b8'>No withdrawals yet</td></tr>"
    body=f"<div class='card'><h2 style='margin:0'>Withdraw / Disbursements</h2><form method='POST'><p>Phone</p><input name='phone' placeholder='+256...' required><p>Payee Name</p><input name='payee' placeholder='Name' required><p>Amount</p><input name='amount' type='number' placeholder='10000' required><p>Method</p><select name='method'><option>MTN</option><option>Airtel</option><option>Bank</option></select><br><button style='width:100%'>Request Withdraw</button></form></div><br><div class='card'><h2 style='margin:0'>History</h2><table style='margin-top:12px'><thead><tr><th>Payee</th><th>Phone</th><th>Amount</th><th>Method</th><th>Status</th></tr></thead><tbody>{r}</tbody></table></div>"
    return page(o,'disb','Disbursements',body)
@app.route('/agent-pos', methods=['GET','POST'])
def agent_pos():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        pkg=request.form.get('package','DAILY'); price=int(request.form.get('price',1000) or 1000)
        code=''.join(random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,pkg,price,'ACTIVE')); d.commit()
        return page(o,'pos','Agent PoS',f"<div class='card'><h2>Voucher Created!</h2><h1 style='color:#e60000;letter-spacing:4px'>{code}</h1><p>{pkg} - UGX {price:,}</p><a href='/agent-pos'><button>Sell Another</button></a></div>")
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    btns="".join([f"<button type='button' class='pkgBtn' onclick=\"document.getElementById('posPkg').value='{p['name']}';document.getElementById('posPrice').value='{p['price']}';document.getElementById('posPriceTxt').innerText='UGX {p['price']:,}';\" style='background:#1e293b;border:1px solid #334155;margin:4px'>{p['name']} - UGX {p['price']:,}</button>" for p in ps]) or "<p>No packages yet. Add in Packages.</p>"
    body=f"<div class='card'><h2 style='margin:0'>Agent PoS - Sell Voucher</h2><p style='color:#94a3b8'>Tap a package, then Sell.</p><div>{btns}</div><form method='POST'><input type='hidden' id='posPkg' name='package' value='DAILY'><input type='hidden' id='posPrice' name='price' value='1000'><p>Selected: <b id='posPriceTxt'>UGX 1,000</b></p><button style='width:100%;padding:14px'>Sell Voucher</button></form></div>"
    return page(o,'pos','Agent PoS',body)
@app.route('/users/staff')
def users_staff():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card'><h2 style='margin:0'>Staff</h2><p style='color:#94a3b8'>You are the Owner. Add staff from here soon.</p><table><thead><tr><th>Name</th><th>Role</th><th>Status</th></tr></thead><tbody><tr><td><b>"+o['name']+"</b></td><td>Owner</td><td><span class='badge-green'>ACTIVE</span></td></tr></tbody></table></div>"
    return page(o,'users','Staff',body)
@app.route('/users/customers')
def users_customers():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card'><h2 style='margin:0'>Customers</h2><p style='color:#94a3b8'>Customers appear after they buy vouchers.</p></div>"
    return page(o,'users','Customers',body)
@app.route('/users/roles')
def users_roles():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card'><h2 style='margin:0'>Roles</h2><p>Owner - Full access<br>Agent - Sell vouchers only<br>Staff - View sales</p></div>"
    return page(o,'users','Roles',body)
@app.route('/float')
def float_bal():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    body=f"<div class='card red-top'><p style='color:#94a3b8'>Float Balance</p><h2>UGX {int(tot):,}</h2><p style='color:#94a3b8'>Available float from sales</p></div>"
    return page(o,'float','Float Balance',body)
@app.route('/float/topup', methods=['GET','POST'])
def float_topup():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>Float topped up!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card'><h2 style='margin:0'>Top Up Float</h2><form method='POST'><p>Amount</p><input name='amount' type='number' placeholder='50000' required><p>Method</p><select name='method'><option>MTN</option><option>Airtel</option><option>Bank</option></select><br><button style='width:100%'>Top Up</button></form></div>"""
    return page(o,'float','Top Up Float',body)
@app.route('/float/history')
def float_history():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card'><h2 style='margin:0'>Float History</h2><p style='color:#94a3b8'>No history yet.</p></div>"
    return page(o,'float','Float History',body)
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)
