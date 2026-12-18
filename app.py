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
        g.db.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, owner_id INTEGER, dns_url TEXT, phone1 TEXT, phone2 TEXT, hotspot_name TEXT, captive_tpl TEXT)")
        g.db.execute("CREATE TABLE IF NOT EXISTS sms_settings(owner_id INTEGER PRIMARY KEY, agent_sales INTEGER, realtime_momo INTEGER, delayed_reminder INTEGER, delay_minutes INTEGER, credit INTEGER)")
        g.db.execute("CREATE TABLE IF NOT EXISTS gateways(owner_id INTEGER, name TEXT, enabled INTEGER, sort INTEGER, pref TEXT, PRIMARY KEY(owner_id,name))")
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
/* ===== BOTH SCROLLBARS - SHORT HALF WAY - 15px - RED ===== */
.side::-webkit-scrollbar{width:4px !important}
.side::-webkit-scrollbar-track{background:transparent !important}
.side::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:15px !important;max-height:20px !important;height:15px !important}
.main::-webkit-scrollbar{width:4px !important}
.main::-webkit-scrollbar-track{background:transparent !important}
.main::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:15px !important;max-height:20px !important;height:15px !important}
::-webkit-scrollbar{width:4px !important;height:4px !important}
::-webkit-scrollbar-track{background:transparent !important}
::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:15px !important;max-height:20px !important}
::-webkit-scrollbar-corner{background:transparent !important}
*{scrollbar-color:#e60000 transparent;scrollbar-width:thin}
*{box-sizing:border-box}body{margin:0;font-family:Arial;background:#0f172a;color:white}
.wrap{display:flex}.side{width:240px;background:#111c33;padding:16px 16px 100px 16px;height:100vh;position:fixed;overflow-y:scroll !important;overflow-x:hidden;border-right:1px solid #1e293b;scrollbar-width:thin;scrollbar-color:#e60000 transparent}
.side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px 10px;border-radius:8px;font-size:14px}
.side a:hover,.side a.on{background:#e60000;color:white}
.drop{cursor:pointer;display:flex;justify-content:space-between;color:#cbd5e1;padding:10px;border-radius:8px;font-size:14px}
.drop:hover{background:#1e293b}
.main{flex:1;padding:20px;margin-left:240px;overflow-y:auto;max-height:100vh;scrollbar-width:thin;scrollbar-color:#e60000 transparent}.top{display:flex;justify-content:space-between;align-items:center;position:relative}
table{width:100%;border-collapse:collapse}th,td{padding:13px;text-align:left;border-bottom:1px solid #1e293b;font-size:14px}th{color:#94a3b8;font-weight:normal}
tr.sel{background:#1e293b!important}button{background:#e60000;color:white;border:0;padding:10px 16px;border-radius:8px;font-weight:bold;cursor:pointer}
input,select,textarea{padding:11px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white;width:100%;margin:6px 0}
.menu{display:none;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;z-index:99}
.card{background:#1e293b;border-radius:14px;padding:18px;border:1px solid #334155}.red-top{border-top:4px solid #e60000!important}
.badge{background:#e60000;color:white;padding:4px 12px;border-radius:20px;font-size:12px}.badge-green{background:#22c55e;color:white;padding:4px 10px;border-radius:20px;font-size:12px}
.badge-grey{background:#e2e8f0;color:#111;padding:4px 10px;border-radius:20px;font-size:12px}.badge-yellow{background:#eab308;color:#111;padding:4px 12px;border-radius:20px;font-size:12px}
.pgbtn{background:#1e293b!important;color:#94a3b8!important;border:1px solid #334155!important}
.sw{position:relative;display:inline-block;width:44px;height:24px}.sw input{opacity:0;width:0;height:0}.sw span{position:absolute;inset:0;background:#334155;border-radius:20px}
.sw span:before{content:'';position:absolute;width:18px;height:18px;background:#94a3b8;border-radius:50%;top:3px;left:3px}
.sw input:checked+span{background:#e2e8f0}.sw input:checked+span:before{left:23px;background:#0f172a}
.bar{width:28px;background:#e60000;border-radius:4px 4px 0 0}
pre{background:#0f172a;border:1px solid #334155;border-radius:10px;padding:14px;overflow-x:auto;font-size:12px;line-height:1.5;white-space:pre-wrap;word-break:break-word;color:#e2e8f0;max-height:380px;overflow-y:auto}
pre::-webkit-scrollbar{width:4px !important}
pre::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:15px !important;max-height:20px !important}
@media(max-width:700px){.side{display:none}.main{margin-left:0}}
</style>"""

BASE_JS = """<script>
function tog(id){var t=document.getElementById(id);var was=t.style.display=='block';['profileMenu','themeMenu','colMenu','salesDrop','usersDrop','floatDrop','setDrop'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'});t.style.display=was?'none':'block';if(event)event.stopPropagation()}
document.addEventListener('click',function(){['profileMenu','themeMenu','colMenu'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'})})
function updateSel(){var cks=document.querySelectorAll('.rowck');var n=0;cks.forEach(function(c){var tr=c.closest('tr');if(c.checked){n++;if(tr)tr.classList.add('sel')}else{if(tr)tr.classList.remove('sel')}});var e=document.getElementById('selCount');if(e)e.innerText=n+' of '+cks.length+' row(s) selected.'}
function selectAll(el){document.querySelectorAll('.rowck').forEach(function(c){c.checked=el.checked});updateSel()}
function filterTable(q){var qq=q.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){r.style.display=r.innerText.toLowerCase().includes(qq)?'':'none'})}
function pickPkg(name,price){document.getElementById('posPkg').value=name;document.getElementById('posPrice').innerText='UGX '+Number(price).toLocaleString();var btns=document.querySelectorAll('.pkgBtn');btns.forEach(function(b){b.style.background='#1e293b';b.style.border='1px solid #334155'});event.currentTarget.style.background='#e60000';event.currentTarget.style.border='1px solid #e60000'}
function copyLink(){var e=document.getElementById('remoteLink');e.select();document.execCommand('copy');document.getElementById('copyMsg').innerText='✅ Copied!'}
function fillRecipient(phone,name){document.getElementById('disPhone').value=phone;document.getElementById('disPayee').value=name;document.getElementById('disForm').style.display='block';window.scrollTo(0,0)}
function copyScript(id,msgId){var e=document.getElementById(id);var t=document.createElement('textarea');t.value=e.innerText;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);document.getElementById(msgId).innerText='✅ Copied! Paste in MikroTik Terminal';}
</script>"""

def sidebar(o, active=""):
    def a(path, label, key):
        cls = "on" if active == key else ""
        return f"<a href='{path}' class='{cls}'>{label}</a>"
    sales = "<div class='drop' onclick=\"tog('salesDrop')\">💰 Sales <span>▾</span></div><div id='salesDrop' style='display:none'><a href='/sales' style='padding-left:26px'>📊 Overview</a><a href='/sales/vouchers' style='padding-left:26px'>🎟️ Voucher Sales</a><a href='/transactions' style='padding-left:26px'>💸 Transactions</a><a href='/sales/disbursements' style='padding-left:26px'>🧾 Disbursements</a></div>"
    users = "<div class='drop' onclick=\"tog('usersDrop')\">👥 Users <span>▾</span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:26px'>Staff</a><a href='/users/customers' style='padding-left:26px'>Customers</a><a href='/users/roles' style='padding-left:26px'>Roles</a></div>"
    floatm = "<div class='drop' onclick=\"tog('floatDrop')\">💳 Float <span>▾</span></div><div id='floatDrop' style='display:none'><a href='/float' style='padding-left:26px'>💰 Float Balance</a><a href='/float/topup' style='padding-left:26px'>➕ Top Up Float</a><a href='/float/history' style='padding-left:26px'>📜 History</a></div>"
    sett = "<div class='drop' onclick=\"tog('setDrop')\">⚙️ Settings <span>▾</span></div><div id='setDrop' style='display:none'><a href='/settings' style='padding-left:26px'>General</a><a href='/settings/routers' style='padding-left:26px'>Routers</a><a href='/settings/captive' style='padding-left:26px'>Captive Templates</a><a href='/settings/sms' style='padding-left:26px'>SMS</a><a href='/settings/payments' style='padding-left:26px'>Payment Gateways</a><a href='/settings/advanced' style='padding-left:26px'>Advanced</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/router/script','🛠️ MikroTik Auto-Fix','mikrotik')}{a('/analytics','📊 Usage Analytics','analytics')}{a('/support','🛟 Support Hub','support')}{sales}{floatm}{users}{a('/packages','📦 Packages','packages')}{a('/transactions','💸 Transactions','trans')}{a('/sales/disbursements','🧾 Disbursements','disb')}{a('/agent-pos','🏪 Agent PoS','pos')}{a('/vouchers','🎟️ Vouchers','vouchers')}{a('/remote','🌐 Remote Access','remote')}{sett}<div style='height:40px'></div></div>"

def topbar(o):
    return f"<div class='top'><div><h1 style='margin:0;font-size:22px'>{o['name']} WiFi</h1><small style='color:#94a3b8'>{o['email']}</small></div><div style='display:flex;gap:10px;align-items:center'><button onclick=\"tog('themeMenu');event.stopPropagation()\" style='background:#1e293b;color:white;border:1px solid #334155'>Theme</button><div onclick=\"tog('profileMenu');event.stopPropagation()\" style='width:40px;height:40px;border-radius:50%;background:#e60000;color:white;display:flex;align-items:center;justify-content:center;font-weight:bold;cursor:pointer'>{o['name'][0].upper()}</div></div><div id='profileMenu' class='menu' style='position:absolute;right:0;top:60px;width:240px'><div><b>{o['name']}</b><br><small style='color:#94a3b8'>{o['email']}</small></div><a href='/account' style='display:block;padding:10px;color:white;text-decoration:none'>Manage account</a><a href='/logout' style='display:block;padding:10px;color:white;text-decoration:none'>Sign out</a></div><div id='themeMenu' class='menu' style='position:absolute;right:60px;top:60px;width:150px'><div style='padding:8px'>☀️ Light</div><div style='padding:8px'>🌙 Dark</div><div style='padding:8px'>💻 System</div></div></div>"

def page(o, active, title, body):
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,active)}<div class='main'>{topbar(o)}<h1>{title}</h1>{body}</div></div></body></html>"

@app.route('/')
def home(): return redirect('/login')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        d=db()
        try: d.execute("INSERT INTO owners(name,email,password) VALUES(?,?,?)",(request.form['name'],request.form['email'],request.form['password'])); d.commit()
        except: return "Email already used <a href='/register'>Back</a>"
        u=d.execute("SELECT * FROM owners WHERE email=?", (request.form['email'],)).fetchone()
        session['owner_id']=u['id']; return redirect('/dashboard')
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}::-webkit-scrollbar{width:4px}::-webkit-scrollbar-thumb{background:#e60000;border-radius:10px;min-height:15px;max-height:20px}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>🔴 RONCOM WiFi</h1><h2>Register</h2><form method='POST'><input name='name' placeholder='Full Name' required><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Register</button></form><p><a href='/login' style='color:white'>Login</a></p></div></body></html>"

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM owners WHERE email=? AND password=?", (request.form['email'],request.form['password'])).fetchone()
        if u: session['owner_id']=u['id']; return redirect('/dashboard')
        return "Wrong login <a href='/login'>Back</a>"
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}::-webkit-scrollbar{width:4px}::-webkit-scrollbar-thumb{background:#e60000;border-radius:10px;min-height:15px;max-height:20px}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>🔴 RONCOM WiFi</h1><h2>Login</h2><form method='POST'><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Login</button></form><p><a href='/register' style='color:white'>Register</a></p></div></body></html>"

@app.route('/logout')
def logout(): session.clear(); return redirect('/login')
@app.route('/account')
def account():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'',"Account",f"<div class='card'><p><b>Name:</b> {o['name']}</p><p><b>Email:</b> {o['email']}</p><a href='/dashboard'><button>Back</button></a></div>")

@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    net=int(tot) if tot else 0; bal=int(net*0.8)-int(disb)
    body=f"<div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {net:,}</h2><small>{cnt} Vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Balance</p><h2>UGX {bal:,}</h2><small>After withdrawals</small></div><div class='card red-top'><p style='color:#94a3b8'>Vouchers</p><h2>{cnt}</h2><small>Total sold</small></div><div class='card red-top'><p style='color:#94a3b8'>System</p><h2>ONLINE</h2><small>MikroTik Connected</small></div></div><div style='display:flex;gap:10px'><a href='/packages'><button>Manage Packages</button></a><a href='/vouchers'><button style='background:#1e293b;border:1px solid #334155'>Vouchers</button></a><a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>💸 Withdraw</button></a><a href='/settings'><button style='background:#1e293b;border:1px solid #334155'>⚙️ Settings</button></a></div>"
    return page(o,'dash','Dashboard',body)

# ===== SETTINGS -> GENERAL - LIKE XENFI =====
@app.route('/settings', methods=['GET','POST'])
def settings_profile():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    s=d.execute("SELECT * FROM settings WHERE owner_id=?", (o['id'],)).fetchone()
    if not s:
        d.execute("INSERT INTO settings(owner_id,dns_url,phone1,phone2,hotspot_name,captive_tpl) VALUES(?,?,?,?,?,?)",(o['id'],"https://wifi.roncom.com","+256 200930033","+256704148111","RONCOM WiFi","template1")); d.commit()
        s=d.execute("SELECT * FROM settings WHERE owner_id=?", (o['id'],)).fetchone()
    msg=""
    if request.method=='POST':
        if 'dns_url' in request.form:
            d.execute("UPDATE settings SET dns_url=? WHERE owner_id=?", (request.form['dns_url'], o['id'])); d.commit(); msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ DNS Configuration Updated!</p>"
        elif 'phone1' in request.form:
            d.execute("UPDATE settings SET phone1=?, phone2=? WHERE owner_id=?", (request.form['phone1'], request.form.get('phone2',''), o['id'])); d.commit(); msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Customer Support Phones Updated!</p>"
        elif 'hotspot_name' in request.form:
            d.execute("UPDATE settings SET hotspot_name=? WHERE owner_id=?", (request.form['hotspot_name'], o['id'])); d.commit(); msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Hotspot Name Updated!</p>"
        s=d.execute("SELECT * FROM settings WHERE owner_id=?", (o['id'],)).fetchone()
    body=f"""
    {msg}
    <p style='color:#94a3b8;font-size:16px;margin:0'>Configure your hotspot's public-facing and operational details. Each setting can be updated independently.</p><br>
    <div class='card' style='background:#0f172a;border:1px solid #334155'><h2 style='margin:0'>🔴 Hotspot Name</h2><p style='color:#94a3b8'>Name customers see when they connect</p><form method='POST'><p>Hotspot Name</p><input name='hotspot_name' value="{s['hotspot_name']}" required><br><button style='width:100%;padding:14px;background:#94a3b8;color:#111'>✓ Update Hotspot Name</button></form></div><br>
    <div class='card' style='background:#0f172a;border:1px solid #334155'><h2 style='margin:0'>🌐 DNS Configuration</h2><p style='color:#94a3b8'>Set the DNS server URL for your hotspot network</p><form method='POST'><p>DNS Server URL</p><input name='dns_url' value="{s['dns_url']}" placeholder='https://wifi.roncom.com' required><br><button style='width:100%;padding:14px;background:#94a3b8;color:#111'>✓ Update DNS Configuration</button></form></div><br>
    <div class='card' style='background:#0f172a;border:1px solid #334155'><h2 style='margin:0'>📞 Customer Support Phones</h2><p style='color:#94a3b8'>Configure up to two phone numbers for customer support</p><form method='POST'><p>Primary Phone Number</p><input name='phone1' value="{s['phone1']}" placeholder='+256...' required><p>Secondary Phone Number (Optional)</p><input name='phone2' value="{s['phone2']}" placeholder='+256...'><br><button style='width:100%;padding:14px;background:#94a3b8;color:#111'>✓ Update Customer Support Phones</button></form></div><br>
    <div class='card'><h2 style='margin:0'>👤 Owner Profile</h2><p style='color:#94a3b8'>{o['name']} • {o['email']} • Owner • Super Admin</p><a href='/account'><button style='background:#1e293b;border:1px solid #334155'>Manage Account →</button></a></div>
    """
    return page(o,'settings','Hotspot Settings',body)

@app.route('/settings/routers', methods=['GET','POST'])
def settings_routers():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Router saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}
    <div class='card red-top'><h2 style='margin:0'>📡 Routers</h2><p style='color:#94a3b8'>MikroTik + Ruijie routers connected to RONCOM</p>
    <table><thead><tr><th>Name</th><th>IP</th><th>Model</th><th>Status</th></tr></thead><tbody>
    <tr><td><b>Main Router - Kampala</b></td><td>192.168.88.1</td><td>MikroTik hAP ax²</td><td><span class='badge-green'>ONLINE</span></td></tr>
    <tr><td><b>Ruijie Gateway</b></td><td>192.168.0.1</td><td>Ruijie Gateway</td><td><span class='badge-green'>ONLINE</span></td></tr>
    </tbody></table><br>
    <form method='POST'><p>Router Name</p><input name='name' placeholder='e.g Branch 2 Router' required><p>Router IP</p><input name='ip' placeholder='192.168.88.1' required><p>API Username</p><input name='user' value='roncom-api'><p>API Password</p><input name='pass' type='password' placeholder='Roncom123!'><br><button style='width:100%;padding:14px'>+ Add Router →</button></form></div>
    <br><a href='/router/script'><button style='background:#1e293b;border:1px solid #334155'>🛠️ Auto-Fix Script →</button></a>"""
    return page(o,'settings','Routers',body)

@app.route('/settings/captive', methods=['GET','POST'])
def settings_captive():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    s=d.execute("SELECT * FROM settings WHERE owner_id=?", (o['id'],)).fetchone()
    if not s:
        d.execute("INSERT INTO settings(owner_id,dns_url,phone1,phone2,hotspot_name,captive_tpl) VALUES(?,?,?,?,?,?)",(o['id'],"https://wifi.roncom.com","+256 200930033","+256704148111","RONCOM WiFi","template1")); d.commit()
        s=d.execute("SELECT * FROM settings WHERE owner_id=?", (o['id'],)).fetchone()
    msg=""
    if request.method=='POST' and 'captive_tpl' in request.form:
        d.execute("UPDATE settings SET captive_tpl=? WHERE owner_id=?", (request.form['captive_tpl'], o['id'])); d.commit()
        msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Captive Template Saved! Active: "+request.form['captive_tpl']+"</p>"
        s=d.execute("SELECT * FROM settings WHERE owner_id=?", (o['id'],)).fetchone()
    active = s['captive_tpl'] if s and s['captive_tpl'] else 'template1'
    b1 = "2px solid #e60000" if active=='template1' else "1px solid #334155"
    b2 = "2px solid #e60000" if active=='template2' else "1px solid #334155"
    t1 = "<span class='badge'>ACTIVE</span>" if active=='template1' else "<span class='badge-grey'>NOT ACTIVE</span>"
    t2 = "<span class='badge'>ACTIVE</span>" if active=='template2' else "<span class='badge-grey'>NOT ACTIVE</span>"
    body=f"""
    {msg}
    <p style='color:#94a3b8;font-size:16px;margin:0'>Choose what customers see when they connect to RONCOM WiFi. 2 Templates like XenFi.</p><br>
    <div style='display:grid;grid-template-columns:1fr 1fr;gap:16px'>
      <div class='card' style='background:#0f172a;border:{b1};text-align:center'><div style='background:#111c33;border-radius:12px;padding:20px'><h2 style='margin:0'>🔴 RONCOM</h2><p style='color:#94a3b8'>WiFi</p><input placeholder='Enter Voucher Code' style='text-align:center'><button style='width:100%;margin-top:8px'>Connect →</button><p style='color:#94a3b8;font-size:12px'>Support: {s['phone1']} • {s['phone2']}</p></div><h2 style='margin:10px 0 5px'>Template 1 - Dark Red</h2><p style='color:#94a3b8;margin:0'>Modern Dark • Default</p><br>{t1}<br><br><div style='display:flex;gap:8px'><a href='/captive/template1' target='_blank' style='flex:1'><button style='width:100%;background:#1e293b;border:1px solid #334155'>👁️ Preview</button></a><form method='POST' style='flex:1;margin:0'><input type='hidden' name='captive_tpl' value='template1'><button style='width:100%'>✓ Use Template 1</button></form></div></div>
      <div class='card' style='background:#0f172a;border:{b2};text-align:center'><div style='background:white;border-radius:12px;padding:20px;color:#111'><h2 style='margin:0;color:#111'>RONCOM WiFi</h2><p style='color:#555'>Welcome! Buy a voucher to connect</p><input placeholder='Voucher Code' style='text-align:center;background:white;color:#111;border:1px solid #ddd'><button style='width:100%;margin-top:8px;background:#111;color:white'>Connect →</button><p style='color:#888;font-size:12px'>Support: {s['phone1']} • {s['phone2']}</p></div><h2 style='margin:10px 0 5px'>Template 2 - Light White</h2><p style='color:#94a3b8;margin:0'>Clean Light • Shops</p><br>{t2}<br><br><div style='display:flex;gap:8px'><a href='/captive/template2' target='_blank' style='flex:1'><button style='width:100%;background:#1e293b;border:1px solid #334155'>👁️ Preview</button></a><form method='POST' style='flex:1;margin:0'><input type='hidden' name='captive_tpl' value='template2'><button style='width:100%'>✓ Use Template 2</button></form></div></div>
    </div><br>
    <div class='card red-top'><h2 style='margin:0'>📜 MikroTik Scripts - Copy To Router</h2><p style='color:#94a3b8'>Paste in Winbox → Files → hotspot/login.html</p><div style='display:flex;gap:10px;flex-wrap:wrap'><a href='/captive/script1'><button style='background:#1e293b;border:1px solid #334155'>📋 Copy Template 1 Script</button></a><a href='/captive/script2'><button style='background:#1e293b;border:1px solid #334155'>📋 Copy Template 2 Script</button></a><a href='/router/script'><button style='background:#1e293b;border:1px solid #334155'>🛠️ Auto-Fix Script</button></a></div><p style='color:#94a3b8;font-size:13px'>Active: <b style='color:white'>{active}</b> • DNS: <b style='color:white'>{s['dns_url']}</b></p></div>
    """
    return page(o,'settings','Captive Templates',body)

@app.route('/captive/template1', methods=['GET','POST'])
def captive_t1():
    msg=""
    if request.method=='POST':
        code=request.form.get('code','')
        msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Code <b>{code}</b> accepted! Connecting... (Demo)</p>" if code else "<p style='background:#e60000;padding:12px;border-radius:8px'>❌ Enter voucher code</p>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#0f172a;color:white;margin:0;padding:20px}}input{{padding:14px;width:100%;border-radius:10px;border:1px solid #334155;background:#1e293b;color:white;text-align:center;font-size:18px;letter-spacing:4px}}button{{background:#e60000;color:white;border:0;padding:14px;width:100%;border-radius:10px;font-weight:bold;font-size:16px;margin-top:10px}}.pkg{{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:12px;text-align:center}}::-webkit-scrollbar{{width:4px}}::-webkit-scrollbar-thumb{{background:#e60000;border-radius:10px;min-height:15px;max-height:20px}}</style></head><body><div style='max-width:400px;margin:20px auto;text-align:center'><h1 style='font-size:36px;margin:0'>🔴 RONCOM</h1><p style='color:#94a3b8'>WiFi • Fast • Affordable</p>{msg}<form method='POST'><input name='code' placeholder='ENTER VOUCHER CODE' required><button>CONNECT →</button></form><p style='color:#94a3b8'>Or Buy Package:</p><div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'><div class='pkg'><b>3-HOURS</b><br><span style='color:#e60000'>UGX 500</span></div><div class='pkg'><b>DAILY</b><br><span style='color:#e60000'>UGX 1,000</span></div><div class='pkg'><b>12-HOURS</b><br><span style='color:#e60000'>UGX 1,000</span></div><div class='pkg'><b>WEEKLY</b><br><span style='color:#e60000'>UGX 6,000</span></div></div><br><p style='color:#94a3b8;font-size:13px'>Support: +256 200930033 • +256704148111<br>wifi.roncom.com</p><a href='/settings/captive' style='color:#94a3b8;font-size:12px'>← Back to Admin</a></div></body></html>"

@app.route('/captive/template2', methods=['GET','POST'])
def captive_t2():
    msg=""
    if request.method=='POST':
        code=request.form.get('code','')
        msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Code <b>{code}</b> accepted! Connecting...</p>" if code else "<p style='background:#e60000;padding:12px;border-radius:8px'>❌ Enter voucher code</p>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#f1f5f9;color:#111;margin:0;padding:20px}}input{{padding:14px;width:100%;border-radius:10px;border:1px solid #ddd;background:white;color:#111;text-align:center;font-size:18px;letter-spacing:4px}}button{{background:#111;color:white;border:0;padding:14px;width:100%;border-radius:10px;font-weight:bold;font-size:16px;margin-top:10px}}.pkg{{background:white;border:1px solid #ddd;border-radius:10px;padding:12px;text-align:center}}</style></head><body><div style='max-width:400px;margin:20px auto;text-align:center;background:white;border-radius:16px;padding:24px;box-shadow:0 4px 20px rgba(0,0,0,0.1)'><h1 style='font-size:32px;margin:0'>RONCOM WiFi</h1><p style='color:#666'>Welcome! Buy a voucher to connect.</p>{msg}<form method='POST'><input name='code' placeholder='VOUCHER CODE' required><button>CONNECT →</button></form><p style='color:#666'>Or Buy:</p><div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'><div class='pkg'><b>3-HOURS</b><br>UGX 500</div><div class='pkg'><b>DAILY</b><br>UGX 1,000</div><div class='pkg'><b>12-HOURS</b><br>UGX 1,000</div><div class='pkg'><b>WEEKLY</b><br>UGX 6,000</div></div><br><p style='color:#888;font-size:13px'>Support: +256 200930033 • +256704148111</p><a href='/settings/captive' style='color:#888;font-size:12px'>← Back to Admin</a></div></body></html>"

@app.route('/captive/script1')
def captive_script1():
    o=current_owner()
    if not o: return redirect('/login')
    script = """<!-- RONCOM TEMPLATE 1 - MikroTik login.html - DARK RED -->
<html><head><title>RONCOM WiFi</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:Arial;background:#0f172a;color:white;margin:0;padding:20px}input{padding:14px;width:100%;border-radius:10px;border:1px solid #334155;background:#1e293b;color:white;text-align:center;font-size:18px}button{background:#e60000;color:white;border:0;padding:14px;width:100%;border-radius:10px;font-weight:bold}</style></head>
<body><div style="max-width:400px;margin:20px auto;text-align:center"><h1>RONCOM WiFi</h1><p>Fast - Affordable</p>
$(if error)<p style="background:#e60000;padding:10px;border-radius:8px">$(error)</p>$(endif)
<form name="login" action="$(link-login-only)" method="post"><input type="hidden" name="dst" value="$(link-orig)"><input type="hidden" name="popup" value="true">
<input name="username" type="text" placeholder="ENTER VOUCHER CODE" required><input name="password" type="hidden" value="1234">
<button type="submit">CONNECT</button></form>
<p>3-HOURS UGX 500 | DAILY UGX 1,000 | WEEKLY UGX 6,000</p><p style="color:#94a3b8;font-size:13px">Support: +256 200930033 - +256704148111<br>wifi.roncom.com</p></div>
<script>document.login.username.focus();document.login.password.value=document.login.username.value;document.login.username.oninput=function(){document.login.password.value=this.value;}</script></body></html>"""
    body=f"<div class='card'><h2>📋 Template 1 - MikroTik Script</h2><p style='color:#94a3b8'>Copy all → Winbox → Files → hotspot/login.html → Paste → Save</p><pre id='s1'>{script}</pre><button onclick=\"copyScript('s1','m1')\">📋 Copy Script</button><p id='m1' style='color:#22c55e'></p><a href='/settings/captive'><button style='background:#1e293b;border:1px solid #334155'>← Back</button></a></div>"
    return page(o,'settings','Template 1 Script',body)

@app.route('/captive/script2')
def captive_script2():
    o=current_owner()
    if not o: return redirect('/login')
    script = """<!-- RONCOM TEMPLATE 2 - MikroTik login.html - LIGHT WHITE -->
<html><head><title>RONCOM WiFi</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{font-family:Arial;background:#f1f5f9;color:#111;margin:0;padding:20px}input{padding:14px;width:100%;border-radius:10px;border:1px solid #ddd;background:white;color:#111;text-align:center;font-size:18px}button{background:#111;color:white;border:0;padding:14px;width:100%;border-radius:10px;font-weight:bold}</style></head>
<body><div style="max-width:400px;margin:20px auto;text-align:center;background:white;border-radius:16px;padding:24px"><h1>RONCOM WiFi</h1><p>Welcome! Buy a voucher to connect.</p>
$(if error)<p style="background:#e60000;color:white;padding:10px;border-radius:8px">$(error)</p>$(endif)
<form name="login" action="$(link-login-only)" method="post"><input type="hidden" name="dst" value="$(link-orig)"><input type="hidden" name="popup" value="true">
<input name="username" type="text" placeholder="VOUCHER CODE" required><input name="password" type="hidden" value="1234">
<button type="submit">CONNECT</button></form>
<p>3-HOURS UGX 500 | DAILY UGX 1,000 | WEEKLY UGX 6,000</p><p style="color:#888;font-size:13px">Support: +256 200930033 - +256704148111</p></div>
<script>document.login.username.focus();document.login.password.value=document.login.username.value;document.login.username.oninput=function(){document.login.password.value=this.value;}</script></body></html>"""
    body=f"<div class='card'><h2>📋 Template 2 - MikroTik Script</h2><p style='color:#94a3b8'>Copy all → Winbox → Files → hotspot/login.html → Paste → Save</p><pre id='s2'>{script}</pre><button onclick=\"copyScript('s2','m2')\">📋 Copy Script</button><p id='m2' style='color:#22c55e'></p><a href='/settings/captive'><button style='background:#1e293b;border:1px solid #334155'>← Back</button></a></div>"
    return page(o,'settings','Template 2 Script',body)

@app.route('/settings/sms', methods=['GET','POST'])
def settings_sms():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    s=d.execute("SELECT * FROM sms_settings WHERE owner_id=?", (o['id'],)).fetchone()
    if not s:
        d.execute("INSERT INTO sms_settings VALUES(?,?,?,?,?,?)",(o['id'],0,0,0,0,0)); d.commit()
        s=d.execute("SELECT * FROM sms_settings WHERE owner_id=?", (o['id'],)).fetchone()
    msg=""
    if request.method=='POST':
        if 'toggle' in request.form:
            field=request.form['toggle']
            cur=d.execute(f"SELECT {field} FROM sms_settings WHERE owner_id=?", (o['id'],)).fetchone()[0]
            d.execute(f"UPDATE sms_settings SET {field}=? WHERE owner_id=?", (0 if cur else 1, o['id'])); d.commit()
            return redirect('/settings/sms')
        if 'delay_minutes' in request.form:
            d.execute("UPDATE sms_settings SET delay_minutes=?, delayed_reminder=1 WHERE owner_id=?", (int(request.form['delay_minutes'] or 0), o['id'])); d.commit()
            msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Delayed Login Reminder Saved! In "+request.form['delay_minutes']+" minutes</p>"
        if 'topup' in request.form:
            amt=int(request.form['topup'] or 0)
            d.execute("UPDATE sms_settings SET credit=credit+? WHERE owner_id=?", (amt, o['id'])); d.commit()
            msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Account Credit Topped Up! +UGX {amt:,}</p>"
        s=d.execute("SELECT * FROM sms_settings WHERE owner_id=?", (o['id'],)).fetchone()
    def toggle_row(icon, title, desc, field, on):
        checked = "checked" if on else ""
        return f"""<div class='card' style='background:#0f172a;border:1px solid #334155;display:flex;gap:14px;align-items:flex-start'>
        <div style='font-size:24px'>{icon}</div><div style='flex:1'><b style='font-size:18px'>{title}</b><p style='color:#94a3b8;margin:6px 0 0'>{desc}</p></div>
        <form method='POST' style='margin:0'><input type='hidden' name='toggle' value='{field}'><label class='sw'><input type='checkbox' {checked} onchange='this.form.submit()'><span></span></label></form></div>"""
    delay_box = f"""<div class='card' style='background:#0f172a;border:1px solid #334155;margin-top:-8px'>
    <p style='color:#94a3b8;margin:0'>If a client pays via Mobile Money but doesn't log in within a timeframe, send them a reminder SMS with their code.</p><p style='color:#94a3b8'>Leave blank to disable.</p>
    <form method='POST' style='display:flex;gap:8px;align-items:center'><span style='background:#1e293b;border:1px solid #334155;border-radius:8px;padding:10px 12px'>In &nbsp; <input name='delay_minutes' type='number' value='{s['delay_minutes']}' style='width:70px;display:inline-block;margin:0;text-align:center;background:#0f172a'> &nbsp; minutes</span>
    <button style='background:#94a3b8;color:#111;padding:10px 18px'>💾 Save</button></form></div>"""
    credit = s['credit'] or 0
    body=f"""
    {msg}
    <h1 style='margin:0 0 15px'>SMS Settings</h1>
    <div class='card' style='background:#0f172a;border:1px solid #334155'><h2 style='margin:0'>💬 Event Notifications</h2><p style='color:#94a3b8'>Configure which events trigger SMS. These settings save instantly.</p></div><br>
    {toggle_row("👥","Agent Sales","Send SMS to clients immediately when an agent prints or registers a voucher directly to their phone.","agent_sales", s['agent_sales'])}<br>
    {toggle_row("📱","Realtime Mobile Money Purchases","Send SMS code immediately as soon as mobile money payment clears.","realtime_momo", s['realtime_momo'])}<br>
    {toggle_row("🕐","Delayed Login Reminder (Recommended)","If a client pays but doesn't log in, remind them.","delayed_reminder", s['delayed_reminder'])}
    {delay_box}<br>
    <div class='card' style='background:#0f172a;border:1px solid #334155'><div style='display:flex;gap:14px'><div style='font-size:24px'>💳</div><div><h2 style='margin:0'>Platform SMS Billing</h2><p style='color:#94a3b8;margin:6px 0 0'>Transparent usage tracking for messaging.</p></div></div><br><div class='card' style='background:#0f172a;border:1px solid #334155'><p style='color:#94a3b8;margin:0'>Per-Message Rate</p><h1 style='margin:5px 0'>UGX 35 <span style='font-size:16px;color:#94a3b8'>/ SMS</span></h1><p style='color:#94a3b8;margin:15px 0 0'>Available Account Credit</p><h1 style='margin:5px 0;color:#e60000'>UGX {credit:,}</h1></div><br><div class='card' style='background:#1e293b;border:1px solid #334155'><p style='color:#94a3b8;margin:0'>ⓘ SMS fees are deducted from <b style='color:white'>Account Credit</b>. If Credit is 0, system deducts from Hotspot Balances to assure messages never stop.</p></div><br><form method='POST' style='display:flex;gap:10px'><input name='topup' type='number' placeholder='Top up amount e.g 10000' style='flex:1' required><button style='background:white;color:#111;padding:14px 20px;flex:1'>Top Up Account Credit →</button></form></div>
    <br><div class='card'><h2 style='margin:0'>📝 SMS Template</h2><p style='color:#94a3b8'>What customer receives</p><div style='background:#0f172a;border:1px solid #334155;border-radius:10px;padding:14px'>Your RONCOM voucher is <b style='color:#e60000'>CODE</b> for PACKAGE - UGX PRICE. Login at wifi.roncom.com. Support: +256 200930033</div></div>
    """
    return page(o,'settings','SMS Settings',body)

@app.route('/settings/payments', methods=['GET','POST'])
def settings_payments():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    existing=d.execute("SELECT * FROM gateways WHERE owner_id=?", (o['id'],)).fetchall()
    if not existing:
        defaults=[("MTN Mobile Money",1,1,"MTN MoMo Collection"),("Airtel Money",1,2,"Airtel Money"),("Agents",0,3,"Agent Cash Sales"),("Cash",1,4,"Cash Payment"),("Flutterwave",0,5,"Card / Bank")]
        for n,e,s_,p in defaults: d.execute("INSERT INTO gateways VALUES(?,?,?,?,?)",(o['id'],n,e,s_,p))
        d.commit()
    msg=""
    if request.method=='POST':
        if 'toggle' in request.form:
            nm=request.form['toggle']
            cur=d.execute("SELECT enabled FROM gateways WHERE owner_id=? AND name=?", (o['id'],nm)).fetchone()[0]
            d.execute("UPDATE gateways SET enabled=? WHERE owner_id=? AND name=?", (0 if cur else 1, o['id'], nm)); d.commit()
            return redirect('/settings/payments')
        if 'move' in request.form:
            nm, direction = request.form['move'].split('|')
            rows=d.execute("SELECT * FROM gateways WHERE owner_id=? ORDER BY sort", (o['id'],)).fetchall()
            idx=[r['name'] for r in rows].index(nm)
            if direction=='up' and idx>0: other=rows[idx-1]
            elif direction=='down' and idx<len(rows)-1: other=rows[idx+1]
            else: other=None
            if other:
                cur_sort=d.execute("SELECT sort FROM gateways WHERE owner_id=? AND name=?", (o['id'],nm)).fetchone()[0]
                other_sort=other['sort']
                d.execute("UPDATE gateways SET sort=? WHERE owner_id=? AND name=?", (other_sort, o['id'], nm))
                d.execute("UPDATE gateways SET sort=? WHERE owner_id=? AND name=?", (cur_sort, o['id'], other['name'])); d.commit()
            return redirect('/settings/payments')
        if 'gateway' in request.form and 'pref' in request.form:
            d.execute("UPDATE gateways SET pref=? WHERE owner_id=? AND name=?", (request.form['pref'], o['id'], request.form['gateway'])); d.commit()
            msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ {request.form['gateway']} Preferences Saved!</p>"
    rows=d.execute("SELECT * FROM gateways WHERE owner_id=? ORDER BY sort", (o['id'],)).fetchall()
    cards=""
    for i,r in enumerate(rows):
        checked="checked" if r['enabled'] else ""
        status="<span class='badge-green'>ACTIVE • PRIORITY #"+str(i+1)+"</span>" if r['enabled'] and i==0 else "<span class='badge-green'>ACTIVE</span>" if r['enabled'] else "<span class='badge-grey'>OFF</span>"
        icon="🟡" if "MTN" in r['name'] else "🔴" if "Airtel" in r['name'] else "👥" if "Agents" in r['name'] else "💵" if "Cash" in r['name'] else "💳"
        instr={"MTN Mobile Money":"1. Dial *165# → MoMoPay • 2. Enter Merchant Code • 3. Customer approves on phone.","Airtel Money":"1. Dial *185# → Airtel Money • 2. Enter Merchant • 3. Customer approves.","Agents":"Agent prints voucher, collects cash, gives code. Commission 10% auto-added.","Cash":"Customer pays cash at shop, you give voucher code. No API needed.","Flutterwave":"Accept Visa / Mastercard / Bank. Connect Flutterwave API keys in Advanced."}.get(r['name'],"")
        cards+=f"""<div class='card' style='background:#0f172a;border:1px solid #334155;padding:18px'>
        <div style='display:flex;justify-content:space-between;align-items:center'><div style='display:flex;gap:14px;align-items:center'><span style='font-size:22px;color:#94a3b8'>⋮⋮</span><span style='font-size:28px'>{icon}</span><div><b style='font-size:18px'>{r['name']}</b> &nbsp; {status}<br><small style='color:#94a3b8'>Priority #{i+1}</small></div></div>
        <form method='POST' style='margin:0'><input type='hidden' name='toggle' value="{r['name']}"><label class='sw'><input type='checkbox' {checked} onchange='this.form.submit()'><span></span></label></form></div>
        <div style='display:flex;gap:18px;margin:14px 0 0;color:#94a3b8'><span style='color:white;cursor:pointer' onclick="document.getElementById('pref-{i}').style.display='block';document.getElementById('inst-{i}').style.display='none'"><b>Preferences</b></span><span>|</span><span style='cursor:pointer' onclick="document.getElementById('pref-{i}').style.display='none';document.getElementById('inst-{i}').style.display='block'">Instructions</span>
        <span style='margin-left:auto;display:flex;gap:6px'><form method='POST' style='margin:0'><input type='hidden' name='move' value="{r['name']}|up"><button type='submit' style='background:#1e293b;border:1px solid #334155;padding:6px 10px'>↑</button></form><form method='POST' style='margin:0'><input type='hidden' name='move' value="{r['name']}|down"><button type='submit' style='background:#1e293b;border:1px solid #334155;padding:6px 10px'>↓</button></form></span></div>
        <div id='pref-{i}'><form method='POST'><p>Receiver Name / Merchant</p><input name='pref' value="{r['pref']}" required><input type='hidden' name='gateway' value="{r['name']}"><button style='width:100%;padding:12px;background:#94a3b8;color:#111'>Save Preferences</button></form></div>
        <div id='inst-{i}' style='display:none'><p style='color:#94a3b8;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:12px'>{instr}</p></div></div><br>"""
    body=f"""
    {msg}
    <h1 style='margin:0'>Payment Gateways</h1>
    <p style='color:#94a3b8;font-size:16px'>Drag and drop to reorder gateways. The first active gateway will be prioritized.</p>
    {cards}
    <div class='card'><h2 style='margin:0'>💰 How Priority Works</h2><p style='color:#94a3b8'>1. Top ACTIVE gateway = shown first to customers &nbsp; 2. Use ↑ ↓ to move gateway up/down &nbsp; 3. Turn OFF to hide it</p></div>
    """
    return page(o,'settings','Payment Gateways',body)

@app.route('/settings/advanced', methods=['GET','POST'])
def settings_advanced():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Advanced settings saved!</p>" if request.method=='POST' else ""
    body=f"""
    {msg}
    <div class='card red-top'><h2 style='margin:0'>⚙️ Advanced</h2><p style='color:#94a3b8'>API Keys, System, Danger Zone</p>
    <form method='POST'><p>MTN MoMo Subscription Key</p><input name='mtn_sub' placeholder='Paste MTN Subscription Key' type='password'>
    <p>MTN API User ID</p><input name='mtn_user' placeholder='Paste MTN API User'>
    <p>MTN API Key</p><input name='mtn_key' placeholder='Paste MTN API Key' type='password'>
    <p>Environment</p><select name='env'><option>Sandbox - Testing</option><option>Live - Real Money</option></select>
    <p>Webhook URL</p><input name='webhook' value='https://type-roncom-wifi.onrender.com/webhook'>
    <p>Session Timeout (mins)</p><input name='timeout' type='number' value='60'><br><button style='width:100%;padding:14px'>Save Advanced →</button></form></div>
    <br><div class='card' style='border:1px solid #e60000'><h2 style='margin:0;color:#f87171'>Danger Zone</h2><p style='color:#94a3b8'>Clear all vouchers / Reset database</p><button style='background:#1e293b;border:1px solid #e60000'>Clear Vouchers</button> <button style='background:#1e293b;border:1px solid #e60000'>Reset Database</button></div>"""
    return page(o,'settings','Advanced',body)

# ===== OTHER PAGES =====
@app.route('/router')
def router():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card'><h2 style='margin:0'>📡 MikroTik Router</h2><p style='color:#94a3b8'>IP: 192.168.88.1 • Model: hAP ax² • Hotspot: ON</p><p>CPU: <b>32%</b> • Memory: <b>41%</b> • Data: <b>278.29 GB</b></p><br><button>Restart Router</button> <a href='/router/script'><button style='background:#1e293b;border:1px solid #334155'>🛠️ Auto-Fix Script</button></a></div>"
    return page(o,'router','Router',body)

@app.route('/router/script')
def router_script():
    o=current_owner()
    if not o: return redirect('/login')
    autofix = """:put "RONCOM Auto-Fix Started"
:do { /interface bridge add name=bridge-hotspot } on-error={ :put "Bridge OK" }
:do { /ip address add address=192.168.88.1/24 interface=bridge-hotspot network=192.168.88.0 } on-error={ :put "IP OK" }
:do { /ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200 } on-error={}
:do { /ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no } on-error={}
:do { /ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no } on-error={}
:do { /ip hotspot user profile add name="DAILY" session-timeout=1d rate-limit="10M/10M" shared-users=1 } on-error={}
:do { /ip hotspot user profile add name="WEEKLY" session-timeout=7d rate-limit="10M/10M" shared-users=1 } on-error={}
 /ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes
:put "RONCOM Auto-Fix DONE" """
    body=f"<div class='card red-top'><h2 style='margin:0'>🛠️ Auto-Fix Script</h2><p style='color:#94a3b8'>Checks + Fixes everything</p><pre id='fixScript'>{autofix}</pre><button onclick=\"copyScript('fixScript','fixMsg')\">📋 Copy Auto-Fix</button><p id='fixMsg' style='color:#22c55e'></p></div>"
    return page(o,'mikrotik','MikroTik Auto-Fix',body)

@app.route('/analytics')
def analytics():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'analytics','Usage Analytics',"<div class='card'><p style='color:#94a3b8'>See how your WiFi is used - data, users, peak time.</p><p><b>Peak Hour:</b> 7 PM - 9 PM • <b>Device:</b> 82% Phones</p></div>")

@app.route('/support', methods=['GET','POST'])
def support():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'support','Support Hub',"<div class='card'><p>Tickets: <b>4</b> • Open: <b style='color:#e60000'>2</b></p><p style='color:#94a3b8'>WhatsApp: +256 200930033 • Call: +256704148111</p><button style='background:#22c55e'>💬 WhatsApp Support</button></div>")

@app.route('/remote', methods=['GET','POST'])
def remote():
    o=current_owner()
    if not o: return redirect('/login')
    owner_key = f"roncom-{o['id']}-a1b2c3d4"
    radius_cmd = f"""/tool fetch url="https://wifi.roncom.com/api/router/{owner_key}/install" http-header-field="auth=Bearer {owner_key}" dst-path="radius-install.rsc" mode=https; :delay 2s; /import file-name="radius-install.rsc"; :delay 1s; /file remove "radius-install.rsc\""""
    radius_masked = """/tool fetch url="https://wifi.roncom.com/api/router/****/install" http-header-field="auth=**** Bearer ****" dst-path="radius-install.rsc" mode=https; :delay 2s; /import file-name="radius-install.rsc"; :delay 1s; /file remove "radius-install.rsc\""""
    vpn_cmd = f"""/tool fetch url="https://wifi.roncom.com/api/router/{owner_key}/vpn" http-header-field="auth=Bearer {owner_key}" dst-path="vpn.rsc" mode=https; :delay 2s; /import file-name="vpn.rsc"; :delay 1s; /file remove "vpn.rsc\""""
    vpn_masked = """/tool fetch url="https://wifi.roncom.com/api/router/****/vpn" http-header-field="auth=**** Bearer ****" dst-path="vpn.rsc" mode=https; :delay 2s; /import file-name="vpn.rsc"; :delay 1s; /file remove "vpn.rsc\""""
    body=f"""
    <div style='display:flex;gap:14px'><span style='font-size:32px'>📡</span><div><h1 style='margin:0;font-size:28px'>RouterOS Settings</h1><p style='color:#94a3b8'>Manage RouterOS with secure command blocks</p></div></div><br>
    <div class='card' style='background:#0f172a'><h2 style='margin:0'>RADIUS Service Installation</h2><div style='display:flex;gap:8px;margin:12px 0'><span style='background:white;color:#111;padding:6px 14px;border-radius:20px;font-size:13px'>☰ Authentication</span><span style='background:white;color:#111;padding:6px 14px;border-radius:20px;font-size:13px'>✓ Ready</span></div><div style='background:#1e293b;border-radius:12px;padding:16px;position:relative'><span style='position:absolute;top:12px;right:12px;background:#fef3c7;color:#92400e;padding:6px 12px;border-radius:8px;font-size:13px'>Sensitive data masked</span><pre id='radiusMasked' style='background:transparent;border:0;margin:0'>{radius_masked}</pre><pre id='radiusReal' style='background:transparent;border:0;margin:0;display:none'>{radius_cmd}</pre></div><div style='display:flex;gap:10px;margin-top:14px'><button onclick="copyScript('radiusReal','radiusMsg')" style='background:#1e293b;border:1px solid #334155'>📋 Copy</button><button onclick="var m=document.getElementById('radiusMasked');var r=document.getElementById('radiusReal');var show=r.style.display=='none';r.style.display=show?'block':'none';m.style.display=show?'none':'block';this.innerText=show?'🙈 Hide':'👁️ Show'" style='background:#1e293b;border:1px solid #334155'>👁️ Show</button></div><p id='radiusMsg' style='color:#22c55e'></p><div style='border:1px dashed #334155;border-radius:12px;padding:16px'><b>Instructions</b><br><br>1. Copy command<br>2. Paste in router terminal<br>3. Press Enter</div></div><br>
    <div class='card' style='background:#0f172a'><h2 style='margin:0'>Remote Winbox Setup</h2><span style='background:#dbeafe;color:#1e40af;padding:6px 14px;border-radius:20px;font-size:13px'>🌐 VPN</span><p style='color:#94a3b8'>Configure SSTP VPN client connection</p><div style='background:#1e293b;border-radius:12px;padding:16px;position:relative'><span style='position:absolute;top:12px;right:12px;background:#fef3c7;color:#92400e;padding:6px 12px;border-radius:8px;font-size:13px'>Sensitive data masked</span><pre id='vpnMasked' style='background:transparent;border:0;margin:0'>{vpn_masked}</pre><pre id='vpnReal' style='background:transparent;border:0;margin:0;display:none'>{vpn_cmd}</pre></div><div style='display:flex;gap:10px;margin-top:14px'><button onclick="copyScript('vpnReal','vpnMsg')" style='background:#1e293b;border:1px solid #334155'>📋 Copy</button><button onclick="var m=document.getElementById('vpnMasked');var r=document.getElementById('vpnReal');var show=r.style.display=='none';r.style.display=show?'block':'none';m.style.display=show?'none':'block';this.innerText=show?'🙈 Hide':'👁️ Show'" style='background:#1e293b;border:1px solid #334155'>👁️ Show</button></div><p id='vpnMsg' style='color:#22c55e'></p></div><br>
    <div class='card red-top'><h2 style='margin:0'>🔗 Your Live Remote Link</h2><div style='display:flex;gap:10px'><input id='remoteLink' value='https://type-roncom-wifi.onrender.com' readonly style='flex:1;background:#0f172a'><button onclick='copyLink()' style='width:130px'>📋 Copy Link</button></div><p id='copyMsg' style='color:#22c55e'></p></div>
    """
    return page(o,'remote','Remote Access',body)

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
        dur = request.form.get('dur_num','0') + " " + request.form.get('dur_unit','Hours') if 'dur_num' in request.form else request.form.get('duration','24 Hours')
        d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],dur)); d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    rows="".join([f"<tr><td><b>{p['name']}</b></td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td><a href='/package/delete/{p['id']}' style='color:#f87171'>Delete</a></td></tr>" for p in ps])
    body=f"<div style='display:flex;gap:10px;margin:15px 0'><button onclick=\"document.getElementById('addForm').style.display='block'\">+ Create Package</button></div><table><thead><tr><th>Package</th><th>Price</th><th>Duration</th><th></th></tr></thead><tbody>{rows}</tbody></table><div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><h2>Create Package</h2><form method='POST'><input name='name' placeholder='e.g Daily' required><div style='display:flex;gap:10px'><input name='dur_num' type='number' value='0' required><select name='dur_unit' style='width:130px'><option>Hours</option><option>Days</option><option>Weeks</option></select></div><input name='price' type='number' min='500' max='400000' placeholder='Price' required><button style='width:100%'>Create Package</button></form></div></div>"
    return page(o,'packages','Manage Packages',body)

@app.route('/package/delete/<int:id>')
def delete_package(id):
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); d.execute("DELETE FROM packages WHERE id=? AND owner_id=?", (id,o['id'])); d.commit(); return redirect('/packages')

@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        pkg = request.form.get('package','DAILY'); qty = int(request.form.get('qty','10') or 10); length = int(request.form.get('length','6') or 6)
        pr = d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?", (pkg.split(' - ')[0], o['id'])).fetchone()
        for _ in range(qty):
            code = ''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', k=length)); price = pr['price'] if pr else 1000
            d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,pkg,price,'PROVISIONED'))
        d.commit(); return redirect('/vouchers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    rows="".join([f"<tr><td style='color:#22c55e;font-weight:bold'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><span class='badge-grey'>PROVISIONED</span></td></tr>" for v in vs])
    opts="".join([f"<option>{p['name']} - {p['price']}</option>" for p in ps])
    body=f"<div style='display:flex;gap:10px;margin-bottom:15px'><button onclick=\"document.getElementById('addForm').style.display='block'\">Generate</button></div><table><thead><tr><th>Username</th><th>Package</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table><div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><h2>Generate Vouchers</h2><form method='POST'><input name='qty' type='number' value='10' min='1' max='500'><select name='package'>{opts}</select><select name='length'><option value='6'>6 chars</option><option value='8'>8 chars</option></select><button style='width:100%'>Generate Vouchers</button></form></div></div>"
    return page(o,'vouchers','Vouchers',body)

@app.route('/sales')
def sales():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    return page(o,'sales','Sales Overview',f"<div class='card'><h2>UGX {int(tot):,}</h2><p style='color:#94a3b8'>Total Sales</p></div><br><a href='/sales/vouchers'><button>Voucher Sales</button></a> <a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>Disbursements</button></a>")
@app.route('/sales/vouchers')
def sales_vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows="".join([f"<tr><td style='color:#e60000'>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td></tr>" for v in vs])
    return page(o,'sales','Voucher Sales',f"<table><thead><tr><th>Code</th><th>Package</th><th>Amount</th></tr></thead><tbody>{rows}</tbody></table>")
@app.route('/transactions')
def transactions():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows="".join([f"<tr><td>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td></tr>" for v in vs])
    return page(o,'trans','Transactions',f"<table><thead><tr><th>Code</th><th>Package</th><th>Amount</th></tr></thead><tbody>{rows}</tbody></table>")
@app.route('/float')
def float_balance():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bal=int(tot*0.8)-int(disb)
    return page(o,'float','Float Balance',f"<div class='card red-top'><p>Float Balance</p><h2 style='color:#e60000'>UGX {bal:,}</h2></div><br><a href='/float/topup'><button>➕ Top Up Float</button></a> <a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>💸 Withdraw</button></a>")
@app.route('/float/topup', methods=['GET','POST'])
def float_topup():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Top Up received!</p>" if request.method=='POST' else ""
    return page(o,'float','Top Up Float',f"{msg}<div class='card'><form method='POST'><input name='amount' type='number' placeholder='Amount' required><select name='method'><option>MTN Mobile Money</option><option>Airtel Money</option></select><input name='phone' placeholder='+256...' required><br><button style='width:100%'>Top Up Now →</button></form></div>")
@app.route('/float/history')
def float_history():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 10", (o['id'],)).fetchall()
    rows="".join([f"<tr><td>{v['code']}</td><td>+UGX {v['price']:,}</td></tr>" for v in vs])
    return page(o,'float','Float History',f"<table><thead><tr><th>Code</th><th>Amount</th></tr></thead><tbody>{rows}</tbody></table>")
@app.route('/users')
def users(): return redirect('/users/customers')
@app.route('/users/customers')
def users_customers():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'users','Customers',"<table><thead><tr><th>Name</th></tr></thead><tbody><tr><td>DEUSE KANKIRIHO<br><small style='color:#94a3b8'>+256764593348</small></td></tr><tr><td>ROSE KANSIIMA<br><small style='color:#94a3b8'>+256779086466</small></td></tr></tbody></table>")
@app.route('/users/staff')
def users_staff():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'users','Staff',f"<table><tbody><tr><td><b>{o['name']}</b><br><small style='color:#94a3b8'>{o['email']}</small></td></tr></tbody></table>")
@app.route('/users/roles')
def users_roles():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'users','Role Management',"<table><tbody><tr><td>Agent</td></tr><tr><td>Customer</td></tr><tr><td>Super Admin</td></tr></tbody></table>")
@app.route('/sales/disbursements', methods=['GET','POST'])
def sales_disbursements():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    total_disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bal=int(tot*0.8)-int(total_disb)
    msg=""; err=""
    if request.method=='POST':
        amt=int(request.form.get('amount','0') or 0); phone=request.form.get('phone','').strip(); payee=request.form.get('payee','').strip() or o['name']; method=request.form.get('method','MTN Mobile Money')
        if amt<=0: err="Enter amount more than 0"
        elif amt>bal: err=f"Not enough balance! Available UGX {bal:,}"
        elif not phone: err="Enter phone"
        else:
            now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
            d.execute("INSERT INTO disbursements(owner_id,phone,payee,amount,method,status,created_at) VALUES(?,?,?,?,?,?,?)",(o['id'],phone,payee,amt,method,'COMPLETED',now)); d.commit(); return redirect('/sales/disbursements?success=1')
    if request.args.get('success'): msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Withdrawal SUCCESS!</p>"
    if err: msg=f"<p style='background:#e60000;padding:12px;border-radius:8px'>❌ {err}</p>"
    ds=d.execute("SELECT * FROM disbursements WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows="".join([f"<tr><td>{x['created_at']}</td><td>{x['phone']}</td><td>{x['payee']}</td><td>-UGX {x['amount']:,}</td><td><span class='badge-green'>COMPLETED</span></td></tr>" for x in ds])
    body=f"{msg}<h2>UGX {bal:,}</h2><small style='color:#94a3b8'>Available • Total Disbursed UGX {int(total_disb):,}</small><div class='card red-top' style='margin-top:15px'><form method='POST'><input name='payee' placeholder='Payee Name' value='{o['name']}' required><input name='phone' placeholder='+256...' required><input name='amount' type='number' min='1000' max='{bal}' placeholder='Amount' required><select name='method'><option>MTN Mobile Money</option><option>Airtel Money</option><option>Bank Transfer</option></select><br><button style='width:100%'>✅ Confirm Disbursement</button></form></div><br><table><thead><tr><th>Date</th><th>Phone</th><th>Payee</th><th>Amount</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>"
    return page(o,'disb','Disbursements',body)
@app.route('/agent-pos', methods=['GET','POST'])
def agent_pos():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    if not pkgs:
        for n,pr,du in [("3-HOURS",500,"3 Hours"),("12-HOURS",1000,"12 Hours"),("DAILY",1000,"24 Hours"),("WEEKLY",6000,"1 Weeks")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],n,pr,du))
        d.commit(); pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    sold_code=""
    if request.method=='POST':
        pkg_name=request.form.get('package','DAILY'); pkg=d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?", (pkg_name, o['id'])).fetchone(); price=pkg['price'] if pkg else 1000
        sold_code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', k=8))
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],sold_code,f"{pkg_name} - Agent PoS",price,'PROVISIONED')); d.commit()
    pkg_btns="".join([f"<button type='button' class='pkgBtn' onclick=\"pickPkg('{p['name']}',{p['price']})\" style='background:#1e293b;border:1px solid #334155;text-align:left;padding:14px'><b>{p['name']}</b><br><span style='color:#e60000'>UGX {p['price']:,}</span></button>" for p in pkgs])
    success=f"<div style='background:#22c55e;padding:18px;border-radius:12px;text-align:center;margin-bottom:15px'><h2>✅ SOLD! Code: {sold_code}</h2></div>" if sold_code else ""
    body=f"{success}<div class='card'><h2>Sell Voucher</h2><div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>{pkg_btns}</div><form method='POST' style='margin-top:15px'><input type='hidden' name='package' id='posPkg' value='{pkgs[0]['name']}'><input name='phone' placeholder='+256...' required><p>Price: <b id='posPrice' style='color:#e60000'>UGX {pkgs[0]['price']:,}</b></p><button style='width:100%'>💰 SELL NOW</button></form></div>"
    return page(o,'pos','Agent PoS',body)

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
