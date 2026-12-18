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
/* ===== 2 SCROLLBARS - BOTH SHORT 8px, 4px WIDE, RED - LOCKED ===== */
.side::-webkit-scrollbar{width:4px !important}
.side::-webkit-scrollbar-track{background:transparent !important}
.side::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:8px !important;max-height:10px !important;height:8px !important}
.side::-webkit-scrollbar-thumb:hover{background:#e60000 !important}
::-webkit-scrollbar{width:4px !important;height:4px !important}
::-webkit-scrollbar-track{background:transparent !important}
::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:8px !important;max-height:10px !important;height:8px !important}
::-webkit-scrollbar-thumb:hover{background:#ff1a1a !important}
::-webkit-scrollbar-corner{background:#0f172a}
.main::-webkit-scrollbar{width:4px !important}
.main::-webkit-scrollbar-thumb{background:#e60000 !important;border-radius:10px !important;min-height:8px !important;max-height:10px !important;height:8px !important}
*{scrollbar-color:#e60000 #0f172a;scrollbar-width:thin}
*{box-sizing:border-box}body{margin:0;font-family:Arial;background:#0f172a;color:white}
.wrap{display:flex}.side{width:240px;background:#111c33;padding:16px 16px 100px 16px;height:100vh;position:fixed;overflow-y:scroll !important;overflow-x:hidden;border-right:1px solid #1e293b;scrollbar-width:thin;scrollbar-color:#e60000 transparent}
.side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px 10px;border-radius:8px;font-size:14px}
.side a:hover,.side a.on{background:#e60000;color:white}
.drop{cursor:pointer;display:flex;justify-content:space-between;color:#cbd5e1;padding:10px;border-radius:8px;font-size:14px}
.drop:hover{background:#1e293b}
.main{flex:1;padding:20px;margin-left:240px;overflow-y:auto;max-height:100vh}.top{display:flex;justify-content:space-between;align-items:center;position:relative}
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
pre::-webkit-scrollbar{width:4px}pre::-webkit-scrollbar-thumb{background:#e60000;border-radius:10px;min-height:8px !important;max-height:10px !important}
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
function copyScript(id,msgId){var e=document.getElementById(id);var t=document.createElement('textarea');t.value=e.innerText;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);document.getElementById(msgId).innerText='✅ Copied! Paste in Terminal';}
</script>"""

def sidebar(o, active=""):
    def a(path, label, key):
        cls = "on" if active == key else ""
        return f"<a href='{path}' class='{cls}'>{label}</a>"
    sales = "<div class='drop' onclick=\"tog('salesDrop')\">💰 Sales <span>▾</span></div><div id='salesDrop' style='display:none'><a href='/sales' style='padding-left:26px'>📊 Overview</a><a href='/sales/vouchers' style='padding-left:26px'>🎟️ Voucher Sales</a><a href='/transactions' style='padding-left:26px'>💸 Transactions</a><a href='/sales/disbursements' style='padding-left:26px'>🧾 Disbursements</a></div>"
    users = "<div class='drop' onclick=\"tog('usersDrop')\">👥 Users <span>▾</span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:26px'>Staff</a><a href='/users/customers' style='padding-left:26px'>Customers</a><a href='/users/roles' style='padding-left:26px'>Roles</a></div>"
    floatm = "<div class='drop' onclick=\"tog('floatDrop')\">💳 Float <span>▾</span></div><div id='floatDrop' style='display:none'><a href='/float' style='padding-left:26px'>💰 Float Balance</a><a href='/float/topup' style='padding-left:26px'>➕ Top Up Float</a><a href='/float/history' style='padding-left:26px'>📜 History</a></div>"
    sett = "<div class='drop' onclick=\"tog('setDrop')\">⚙️ Settings <span>▾</span></div><div id='setDrop' style='display:none'><a href='/settings' style='padding-left:26px'>⚙️ Settings Hub</a><a href='/settings' style='padding-left:26px'>👤 Profile</a><a href='/settings/general' style='padding-left:26px'>👤 General</a><a href='/settings/wifi' style='padding-left:26px'>📶 WiFi Settings</a><a href='/settings/routers' style='padding-left:26px'>📡 Routers</a><a href='/settings/captive' style='padding-left:26px'>🎨 Captive Templates</a><a href='/settings/sms' style='padding-left:26px'>💬 SMS</a><a href='/settings/payments' style='padding-left:26px'>💳 Payments</a><a href='/settings/gateways' style='padding-left:26px'>💳 Payment Gateways</a><a href='/settings/advanced' style='padding-left:26px'>🔧 Advanced</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/router/script','🛠️ MikroTik Configs','mikrotik')}{a('/analytics','📊 Usage Analytics','analytics')}{a('/support','🛟 Support Hub','support')}{sales}{floatm}{users}{a('/packages','📦 Packages','packages')}{a('/transactions','💸 Transactions','trans')}{a('/sales/disbursements','🧾 Disbursements','disb')}{a('/agent-pos','🏪 Agent PoS','pos')}{a('/vouchers','🎟️ Vouchers','vouchers')}{a('/remote','🌐 Remote Access','remote')}{sett}<div style='height:40px'></div></div>"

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
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}::-webkit-scrollbar{width:4px}::-webkit-scrollbar-thumb{background:#e60000;border-radius:10px;min-height:8px !important;max-height:10px !important}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>🔴 RONCOM WiFi</h1><h2>Register</h2><form method='POST'><input name='name' placeholder='Full Name' required><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Register</button></form><p><a href='/login' style='color:white'>Login</a></p></div></body></html>"

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM owners WHERE email=? AND password=?", (request.form['email'],request.form['password'])).fetchone()
        if u: session['owner_id']=u['id']; return redirect('/dashboard')
        return "Wrong login <a href='/login'>Back</a>"
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}::-webkit-scrollbar{width:4px}::-webkit-scrollbar-thumb{background:#e60000;border-radius:10px;min-height:8px !important;max-height:10px !important}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>🔴 RONCOM WiFi</h1><h2>Login</h2><form method='POST'><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Login</button></form><p><a href='/register' style='color:white'>Register</a></p></div></body></html>"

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
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 4", (o['id'],)).fetchall()
    sales=""; names=["ROMINATE TUSHABOMWE","4f3kg","DEUSE KANKIRIHO","AGATHA BASIIMA"]; times=["16 minutes ago","29 minutes ago","1 hour ago","1 hour ago"]
    for i,v in enumerate(vs):
        nm=names[i] if i<len(names) else "User "+v['code']; tm=times[i] if i<len(times) else "Recently"
        extra="Printed Voucher • " if i==1 else ""
        sales+=f"<div style='display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #334155'><div style='width:36px;height:36px;border-radius:50%;background:#334155;display:flex;align-items:center;justify-content:center'>👤</div><div style='flex:1'><b>{nm}</b><br><small style='color:#94a3b8'>{extra}{tm}</small></div><b style='color:#e60000'>+UGX {v['price']:,}</b></div>"
    if not sales: sales="<p style='color:#94a3b8'>No sales yet. Generate vouchers to see sales here.</p>"
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    body=f"<div style='display:flex;justify-content:space-between'><p style='color:#94a3b8;margin:0'>Dec 1, 2026 - Dec 18, 2026</p></div><div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>{cnt} Vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Vouchers Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>From physical vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Balance</p><h2>UGX {bal:,}</h2><small style='color:#94a3b8'>Net balance • After withdrawals</small></div><div class='card red-top'><p style='color:#94a3b8'>System Insights</p><div style='display:flex;gap:15px'><div><b>{cnt}</b><br><small style='color:#94a3b8'>Active</small></div><div><b>32%</b><br><small style='color:#94a3b8'>CPU</small></div><div><b>278.29 GB</b><br><small style='color:#94a3b8'>Data</small></div></div></div></div><div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'><div class='card'><h2 style='margin:0'>Overview</h2><small style='color:#94a3b8'>Totals</small><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:20px'>{bars}</div><div style='display:flex;justify-content:space-between;color:#94a3b8;font-size:12px;margin-top:5px'><span>Dec 1</span><span>Dec 5</span><span>Dec 9</span><span>Dec 13</span><span>Dec 17</span></div></div><div class='card'><h2 style='margin:0'>Recent Sales</h2><small style='color:#94a3b8'>You made {cnt} sales today.</small>{sales}<p style='color:#94a3b8;font-size:12px'>Showing {min(cnt,4)} recent sales</p></div></div><br><a href='/packages'><button>Manage Packages</button></a> <a href='/vouchers'><button style='background:#1e293b;border:1px solid #334155'>Vouchers</button></a> <a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>💸 Withdraw</button></a>"
    return page(o,'dash','Dashboard',body)

@app.route('/remote', methods=['GET','POST'])
def remote():
    o=current_owner()
    if not o: return redirect('/login')
    msg=""
    if request.method=='POST':
        msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Remote access updated! Device <b>{request.form.get('device','')}</b> added.</p>"
    link=f"https://roncom-{o['id']}-wifi.onrender.com"
    body=f"""
    {msg}
    <p style='color:#94a3b8;margin:0'>Control your RONCOM WiFi from anywhere - phone, laptop, anywhere in Uganda.</p>
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:15px 0'>
      <div class='card red-top'><p style='color:#94a3b8'>Remote Status</p><h2 style='color:#22c55e'>● ONLINE</h2><small>Reachable from internet</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Connected Devices</p><h2>2</h2><small>Phone + Laptop</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Last Access</p><h2>Just Now</h2><small>From Kampala, UG</small></div>
    </div>
    <div class='card red-top'><h2 style='margin:0'>🔗 Your Live Remote Link</h2><p style='color:#94a3b8'>Open this link on any phone / laptop to manage your WiFi. No need to be at home.</p>
    <div style='display:flex;gap:10px'><input id='remoteLink' value='{link}' readonly style='flex:1;background:#0f172a'><button onclick='copyLink()' style='width:130px'>📋 Copy Link</button></div><p id='copyMsg' style='color:#22c55e'></p>
    <div style='display:flex;gap:10px;flex-wrap:wrap'><a href='/dashboard'><button>Open Dashboard Remotely →</button></a><a href='/agent-pos'><button style='background:#1e293b;border:1px solid #334155'>Open Agent PoS →</button></a><a href='/router'><button style='background:#1e293b;border:1px solid #334155'>Open Router →</button></a></div></div>
    <br><div style='display:grid;grid-template-columns:1.3fr 1fr;gap:12px'>
      <div class='card'><h2 style='margin:0'>Remote Devices</h2><table style='margin-top:10px'><thead><tr><th>Device</th><th>Location</th><th>Last Active</th><th>Status</th></tr></thead><tbody>
        <tr><td>📱 {o['name']} - Phone</td><td>Kampala</td><td>Just now</td><td><span class='badge-green'>ONLINE</span></td></tr>
        <tr><td>💻 {o['name']} - Laptop</td><td>Kampala</td><td>1 hour ago</td><td><span class='badge-green'>ONLINE</span></td></tr>
        <tr><td>📱 Agent Phone</td><td>Kampala</td><td>Yesterday</td><td><span class='badge-grey'>OFFLINE</span></td></tr>
      </tbody></table><br><form method='POST'><p>Add Device - Device Name</p><div style='display:flex;gap:10px'><input name='device' placeholder='e.g My Tablet' style='flex:1' required><button style='width:140px'>+ Add Device</button></div></form></div>
      <div class='card'><h2 style='margin:0'>🔒 Security</h2><br>
        <p><b>Remote Access</b> <span style='float:right;color:#22c55e'><b>ON</b></span></p><label class='sw'><input type='checkbox' checked><span></span></label>
        <p><b>2FA / OTP Login</b> <span style='float:right;color:#22c55e'><b>ON</b></span></p><label class='sw'><input type='checkbox' checked><span></span></label>
        <p><b>Only My IPs</b> <span style='float:right;color:#94a3b8'><b>OFF</b></span></p><label class='sw'><input type='checkbox'><span></span></label>
        <hr style='border:1px solid #334155'><p style='color:#94a3b8;font-size:13px'><b style='color:white'>Access Log:</b><br>• Today 10:42 - Login from Kampala ✅<br>• Yesterday 19:15 - Login from Kampala ✅<br>• Yesterday 08:02 - Failed login blocked ❌</p>
        <button style='background:#1e293b;border:1px solid #334155;width:100%'>Logout All Devices</button></div>
    </div>
    <br><div class='card'><h2 style='margin:0'>How Remote Works</h2><p style='color:#94a3b8'>1. Copy your link above &nbsp; 2. Open it on any phone &nbsp; 3. Login with your email + password &nbsp; 4. Sell vouchers, check sales, restart router - from anywhere!</p></div>
    """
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
        d.commit(); msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Profile saved!</p>"; o=current_owner()
    body=f"""
    {msg}
    <div style='display:grid;grid-template-columns:1fr 1.2fr;gap:12px'>
      <div class='card red-top' style='text-align:center'><div style='width:90px;height:90px;border-radius:50%;background:#e60000;display:flex;align-items:center;justify-content:center;font-size:42px;font-weight:bold;margin:0 auto'>{o['name'][0].upper()}</div><h2 style='margin:10px 0 0'>{o['name']}</h2><p style='color:#94a3b8;margin:5px 0'>{o['email']}</p><span class='badge'>Owner • Super Admin</span><br><br><p style='color:#94a3b8;font-size:13px'>Member since Dec 2026<br>RONCOM WiFi - Kampala, UG</p></div>
      <div class='card'><h2 style='margin:0'>Edit Profile</h2><form method='POST'><p>Full Name</p><input name='name' value='{o['name']}' required><p>Email</p><input name='email' value='{o['email']}' required><p>New Password <small style='color:#94a3b8'>(leave blank to keep old)</small></p><input name='password' type='password' placeholder='New password'><p>Phone</p><input name='phone' placeholder='+256...'><br><button style='width:100%;padding:14px'>Save Profile →</button></form></div>
    </div><br>
    <div class='card'><h2 style='margin:0'>Quick Settings</h2><div style='display:flex;gap:10px;flex-wrap:wrap;margin-top:12px'><a href='/settings/general'><button style='background:#1e293b;border:1px solid #334155'>👤 General</button></a><a href='/settings/wifi'><button style='background:#1e293b;border:1px solid #334155'>📶 WiFi Settings</button></a><a href='/settings/routers'><button style='background:#1e293b;border:1px solid #334155'>📡 Routers</button></a><a href='/settings/captive'><button style='background:#1e293b;border:1px solid #334155'>🎨 Captive</button></a><a href='/settings/sms'><button style='background:#1e293b;border:1px solid #334155'>💬 SMS</button></a><a href='/settings/payments'><button style='background:#1e293b;border:1px solid #334155'>💳 Payments</button></a><a href='/settings/gateways'><button style='background:#1e293b;border:1px solid #334155'>💳 Gateways</button></a><a href='/settings/advanced'><button style='background:#1e293b;border:1px solid #334155'>🔧 Advanced</button></a><a href='/router'><button style='background:#1e293b;border:1px solid #334155'>📡 Router</button></a><a href='/logout'><button style='background:#1e293b;border:1px solid #334155'>🚪 Logout</button></a></div></div>
    """
    return page(o,'settings','Profile Settings',body)
@app.route('/settings/wifi', methods=['GET','POST'])
def settings_wifi():
    o=current_owner()
    if not o: return redirect('/login')
    msg=""
    if request.method=='POST': msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ WiFi settings saved! Hotspot name: {request.form.get('hotspot','RONCOM WiFi')}</p>"
    body=f"""
    {msg}
    <div class='card red-top'><h2 style='margin:0'>📶 WiFi / Hotspot Settings</h2><p style='color:#94a3b8'>What customers see when they connect to your WiFi</p>
    <form method='POST'><p>Hotspot Name (SSID)</p><input name='hotspot' value='RONCOM WiFi' required>
    <p>Welcome Message</p><input name='welcome' value='Welcome to RONCOM WiFi - Buy a voucher to connect!'>
    <p>Login Method</p><select name='login'><option>Voucher Code Only</option><option>Voucher + Phone</option><option>Phone + OTP</option></select>
    <p>Session Timeout</p><select name='timeout'><option>When package expires</option><option>1 Hour idle</option><option>30 Minutes idle</option><option>Never</option></select>
    <div style='display:grid;grid-template-columns:1fr 1fr;gap:12px'>
      <div class='card' style='background:#0f172a'><p><b>Voucher Login</b><br><small style='color:#94a3b8'>Allow voucher codes</small></p><label class='sw'><input type='checkbox' checked><span></span></label> <b style='color:#22c55e'>ON</b></div>
      <div class='card' style='background:#0f172a'><p><b>Auto Disconnect</b><br><small style='color:#94a3b8'>Kick users when package ends</small></p><label class='sw'><input type='checkbox' checked><span></span></label> <b style='color:#22c55e'>ON</b></div>
      <div class='card' style='background:#0f172a'><p><b>SMS Notifications</b><br><small style='color:#94a3b8'>Send code by SMS</small></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div>
      <div class='card' style='background:#0f172a'><p><b>Free Trial</b><br><small style='color:#94a3b8'>Give 5 mins free</small></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div>
    </div><br><button style='width:100%;padding:14px'>Save WiFi Settings →</button></form></div>
    """
    return page(o,'settings','WiFi Settings',body)
@app.route('/settings/payments', methods=['GET','POST'])
def settings_payments():
    o=current_owner()
    if not o: return redirect('/login')
    msg=""
    if request.method=='POST': msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Payment settings saved!</p>"
    body=f"""
    {msg}
    <div class='card red-top'><h2 style='margin:0'>💳 Payment Settings</h2><p style='color:#94a3b8'>Where your sales money goes</p>
    <form method='POST'><p>MTN Mobile Money Number</p><input name='mtn' placeholder='+256...'>
    <p>Airtel Money Number</p><input name='airtel' placeholder='+256...'>
    <p>Bank Account (optional)</p><input name='bank' placeholder='Account number'>
    <p>Agent Commission %</p><select name='comm'><option>10% - Default</option><option>5%</option><option>15%</option><option>20%</option></select>
    <p>Auto Withdraw</p><select name='auto'><option>Manual - I withdraw myself</option><option>Daily at 6 PM</option><option>Weekly on Monday</option></select><br><br><button style='width:100%;padding:14px'>Save Payment Settings →</button></form></div>
    """
    return page(o,'settings','Payment Settings',body)
@app.route('/settings/general', methods=['GET','POST'])
def settings_general():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ General saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>👤 General Settings</h2><p style='color:#94a3b8'>Your business name, WiFi name, timezone, currency</p><form method='POST'><p>Business / Owner Name</p><input name='name' value='{o['name']}' required><p>WiFi Name (SSID)</p><input name='ssid' value='RONCOM WiFi' required><p>Timezone</p><select name='tz'><option>Africa/Kampala (GMT+3)</option><option>Africa/Nairobi</option><option>UTC</option></select><p>Currency</p><select name='cur'><option>UGX - Uganda Shilling</option><option>KES - Kenya Shilling</option><option>USD - Dollar</option></select><p>Support Phone</p><input name='phone' placeholder='+256...'><br><br><button style='width:100%;padding:14px'>Save General →</button></form></div>"""
    return page(o,'settings','General Settings',body)
@app.route('/settings/routers', methods=['GET','POST'])
def settings_routers():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Router saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>📡 Routers</h2><p style='color:#94a3b8'>Add your MikroTik / Ruijie routers</p><form method='POST'><p>Router Name</p><input name='rname' placeholder='e.g Main Router - Shop' required><p>Router IP</p><input name='rip' placeholder='192.168.88.1' required><p>Router Type</p><select name='rtype'><option>MikroTik</option><option>Ruijie Gateway</option><option>Ruijie AP</option><option>Other</option></select><p>API Username</p><input name='apiuser' value='roncom-api'><p>API Password</p><input name='apipass' type='password' value='Roncom123!'><p>API Port</p><input name='apiport' value='8728'><br><br><button style='width:100%;padding:14px'>+ Add Router</button></form></div><br><div class='card'><h2 style='margin:0'>My Routers</h2><table style='margin-top:10px'><thead><tr><th>Name</th><th>IP</th><th>Type</th><th>Status</th></tr></thead><tbody><tr><td><b>Main Router</b></td><td>192.168.88.1</td><td>MikroTik</td><td><span class='badge-green'>ONLINE</span></td></tr><tr><td><b>Ruijie Gateway</b></td><td>192.168.0.1</td><td>Ruijie</td><td><span class='badge-green'>ONLINE</span></td></tr></tbody></table></div>"""
    return page(o,'settings','Routers Settings',body)
@app.route('/settings/captive', methods=['GET','POST'])
def settings_captive():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Captive page saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>🎨 Captive Portal Templates</h2><p style='color:#94a3b8'>What customers see when they connect</p><form method='POST'><p>Template</p><select name='tpl'><option>RONCOM Red - Default</option><option>XenFi Style - Clean White</option><option>Dark - Modern</option><option>Simple - Voucher Only</option></select><p>Logo Text</p><input name='logo' value='RONCOM WiFi'><p>Welcome Message</p><input name='welcome' value='Welcome to RONCOM WiFi - Buy a voucher to connect!'><p>Login Method</p><select name='login'><option>Voucher Code Only</option><option>Voucher + Phone</option><option>Phone + OTP</option></select><div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px'><div class='card' style='background:#0f172a'><p><b>Show Packages on Login</b></p><label class='sw'><input type='checkbox' checked><span></span></label> <b style='color:#22c55e'>ON</b></div><div class='card' style='background:#0f172a'><p><b>Free Trial Button</b></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div></div><br><button style='width:100%;padding:14px'>Save Captive Page →</button></form></div><br><div class='card'><h2 style='margin:0'>Preview</h2><div style='background:#0f172a;border:1px solid #334155;border-radius:12px;padding:20px;text-align:center;margin-top:12px'><h2 style='color:#e60000;margin:0'>🔴 RONCOM WiFi</h2><p style='color:#94a3b8'>Welcome to RONCOM WiFi</p><input placeholder='Enter voucher code' style='max-width:300px'><br><button>Connect →</button><p style='color:#94a3b8;font-size:12px'>3-HOURS 500 • DAILY 1000 • WEEKLY 6000</p></div></div>"""
    return page(o,'settings','Captive Templates',body)
@app.route('/settings/sms', methods=['GET','POST'])
def settings_sms():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ SMS saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>💬 SMS Settings</h2><p style='color:#94a3b8'>Send voucher codes + OTP by SMS</p><form method='POST'><p>SMS Provider</p><select name='prov'><option>Yo Uganda / Egosms</option><option>Africa's Talking</option><option>Twilio</option><option>Manual - Send Myself</option></select><p>API Key / Username</p><input name='apikey' placeholder='Paste API key'><p>Sender ID</p><input name='sender' value='RONCOM'><p>Voucher SMS Template</p><input name='tpl' value='Your RONCOM voucher: {{code}} - {{package}} UGX {{price}}. Connect to RONCOM WiFi.'><div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px'><div class='card' style='background:#0f172a'><p><b>Send Voucher by SMS</b></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div><div class='card' style='background:#0f172a'><p><b>Send OTP by SMS</b></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div></div><br><button style='width:100%;padding:14px'>Save SMS →</button></form></div>"""
    return page(o,'settings','SMS Settings',body)
@app.route('/settings/gateways', methods=['GET','POST'])
def settings_gateways():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Gateways saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>💳 Payment Gateways</h2><p style='color:#94a3b8'>How customers pay - MTN MoMo, Airtel, Flutterwave</p><form method='POST'><p>MTN MoMo Number</p><input name='mtn' placeholder='+256...'><p>MTN API Key</p><input name='mtnkey' placeholder='Paste MTN MoMo API key'><p>Airtel Money Number</p><input name='airtel' placeholder='+256...'><p>Airtel API Key</p><input name='airtelkey' placeholder='Paste Airtel API key'><p>Flutterwave Public Key</p><input name='fwpub' placeholder='FLWPUBK-...'><p>Flutterwave Secret Key</p><input name='fwsec' type='password' placeholder='FLWSECK-...'><div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-top:12px'><div class='card' style='background:#0f172a'><p><b>MTN MoMo</b></p><label class='sw'><input type='checkbox' checked><span></span></label> <b style='color:#22c55e'>ON</b></div><div class='card' style='background:#0f172a'><p><b>Airtel Money</b></p><label class='sw'><input type='checkbox' checked><span></span></label> <b style='color:#22c55e'>ON</b></div><div class='card' style='background:#0f172a'><p><b>Flutterwave</b></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div></div><br><button style='width:100%;padding:14px'>Save Gateways →</button></form></div>"""
    return page(o,'settings','Payment Gateways',body)
@app.route('/settings/advanced', methods=['GET','POST'])
def settings_advanced():
    o=current_owner()
    if not o: return redirect('/login')
    msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Advanced saved!</p>" if request.method=='POST' else ""
    body=f"""{msg}<div class='card red-top'><h2 style='margin:0'>🔧 Advanced</h2><p style='color:#94a3b8'>Danger zone - only change if you know</p><form method='POST'><p>Agent Commission %</p><select name='comm'><option>10% - Default</option><option>5%</option><option>15%</option><option>20%</option></select><p>Auto Disconnect When Package Ends</p><select name='disc'><option>Yes - Kick user</option><option>No - Keep connected</option></select><p>Session Timeout (Idle)</p><select name='idle'><option>When package expires</option><option>30 Minutes idle</option><option>1 Hour idle</option></select><div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px'><div class='card' style='background:#0f172a'><p><b>Maintenance Mode</b><br><small style='color:#94a3b8'>Block new logins</small></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div><div class='card' style='background:#0f172a'><p><b>Debug Logs</b></p><label class='sw'><input type='checkbox'><span></span></label> <b style='color:#94a3b8'>OFF</b></div></div><br><button style='width:100%;padding:14px'>Save Advanced →</button></form></div><br><div class='card' style='border:1px solid #e60000'><h2 style='margin:0'>⚠️ Danger</h2><p style='color:#94a3b8'>Reset all settings to default. This cannot be undone.</p><button style='background:#1e293b;border:1px solid #e60000'>Reset Settings</button></div>"""
    return page(o,'settings','Advanced Settings',body)

@app.route('/support', methods=['GET','POST'])
def support():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        subj=request.form.get('subject',''); msg=request.form.get('message',''); pri=request.form.get('priority','Medium'); name=request.form.get('name','Customer')
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],f"TICKET: {subj} | {name} | {pri} | {msg[:120]}","SUPPORT",0,'OPEN')); d.commit(); return redirect('/support')
    tickets=d.execute("SELECT * FROM vouchers WHERE owner_id=? AND status='OPEN' ORDER BY id DESC", (o['id'],)).fetchall()
    defaults=[("#T-1024","Voucher code not working","DEUSE KANKIRIHO","High","OPEN","2 hours ago"),("#T-1023","Slow internet in evening","ROSE KANSIIMA","Medium","IN PROGRESS","5 hours ago"),("#T-1022","How to buy Weekly package?","ANITA K.","Low","SOLVED","1 day ago"),("#T-1021","Router restarting","PHILIMON K.","High","OPEN","1 day ago")]
    rows=""
    for tid,subj,cust,pri,st,when in defaults:
        badge="<span class='badge'>OPEN</span>" if st=="OPEN" else "<span class='badge-yellow'>IN PROGRESS</span>" if st=="IN PROGRESS" else "<span class='badge-green'>SOLVED</span>"
        pri_c="<span style='color:#f87171'><b>● High</b></span>" if pri=="High" else "<span style='color:#eab308'><b>● Medium</b></span>" if pri=="Medium" else "<span style='color:#94a3b8'><b>● Low</b></span>"
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>{tid}</b></td><td>{subj}</td><td>{cust}</td><td>{pri_c}</td><td>{badge}</td><td style='color:#94a3b8'>{when}</td><td><button style='background:#1e293b;border:1px solid #334155;padding:6px 12px'>Reply</button></td></tr>"
    for t in tickets:
        parts=t['code'].replace('TICKET: ','').split(' | ')
        subj=parts[0] if len(parts)>0 else t['code']; cust=parts[1] if len(parts)>1 else 'Customer'; pri=parts[2] if len(parts)>2 else 'Medium'
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>#T-{1000+t['id']}</b></td><td>{subj}</td><td>{cust}</td><td><span style='color:#eab308'><b>● {pri}</b></span></td><td><span class='badge'>OPEN</span></td><td>Just now</td><td><button style='background:#1e293b;border:1px solid #334155;padding:6px 12px'>Reply</button></td></tr>"
    total=len(defaults)+len(tickets); open_c=sum(1 for x in defaults if x[4]=="OPEN")+len(tickets)
    body=f"""
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin-bottom:15px'>
      <div class='card red-top'><p style='color:#94a3b8'>Total Tickets</p><h2>{total}</h2><small>All time</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Open</p><h2 style='color:#e60000'>{open_c}</h2><small>Needs reply</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>In Progress</p><h2>1</h2><small>Being handled</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Solved</p><h2>1</h2><small>Closed</small></div>
    </div>
    <div style='display:grid;grid-template-columns:1.6fr 1fr;gap:12px'>
      <div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>Tickets</h2><button onclick="document.getElementById('newTicket').style.display='block'">+ New Ticket</button></div>
      <div style='display:flex;gap:10px;margin:12px 0'><input placeholder='Search tickets...' style='flex:1' onkeyup='filterTable(this.value)'><button style='background:#1e293b;border:1px solid #334155;color:white'>Status ▾</button></div>
      <table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>ID</th><th>Subject</th><th>Customer</th><th>Priority</th><th>Status</th><th>Time</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {total} row(s) selected.</p></div>
      <div>
        <div id='newTicket' style='display:none' class='card red-top'><h2 style='margin:0'>New Ticket</h2><form method='POST'><p>Customer Name</p><input name='name' placeholder='e.g DEUSE' required><p>Subject</p><input name='subject' placeholder='e.g Voucher not working' required><p>Priority</p><select name='priority'><option>Low</option><option selected>Medium</option><option>High</option></select><p>Message</p><textarea name='message' rows='3' placeholder='Describe the problem...' required></textarea><br><button style='width:100%'>Create Ticket</button></form></div>
        <div class='card'><h2 style='margin:0'>Quick Help</h2><br><button style='width:100%;background:#22c55e;margin-bottom:8px'>💬 WhatsApp Support</button><button style='width:100%;background:#1e293b;border:1px solid #334155;margin-bottom:8px'>📞 Call: +256 700 000 000</button><button style='width:100%;background:#1e293b;border:1px solid #334155'>❓ FAQ</button><hr style='border:1px solid #334155'><p style='color:#94a3b8;font-size:13px'><b style='color:white'>Common fixes:</b><br>• Voucher not working → Check expiry<br>• Slow internet → Restart router<br>• Can't login → Clear browser / Re-enter code</p></div>
      </div>
    </div>
    """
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
    top_rows="".join([f"<tr><td><b>{n}</b></td><td>{c} sold</td><td>UGX {r:,}</td><td><div style='background:#334155;height:10px;border-radius:10px;overflow:hidden'><div style='background:#e60000;height:10px;width:{min(100, c*20 if c else 5)}%'></div></div></td></tr>" for n,c,r in top]) or "<tr><td colspan='4' style='color:#94a3b8'>No data yet - generate vouchers</td></tr>"
    bars="".join([f"<div style='display:flex;flex-direction:column;align-items:center;gap:4px'><div class='bar' style='height:{h*3}px'></div><small style='color:#94a3b8'>{d_}</small></div>" for h,d_ in [(12,'Mon'),(18,'Tue'),(15,'Wed'),(28,'Thu'),(35,'Fri'),(52,'Sat'),(48,'Sun')]])
    data_gb = round(cnt * 1.8 + 12.5, 1) if cnt else 278.29
    body=f"""
    <p style='color:#94a3b8;margin:0'>See how your WiFi is used - data, users, peak time.</p>
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'>
      <div class='card red-top'><p style='color:#94a3b8'>Total Data Used</p><h2>{data_gb} GB</h2><small style='color:#22c55e'>▲ This week</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Active Users</p><h2>{cnt}</h2><small>Connected this week</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Total Revenue</p><h2>UGX {int(tot):,}</h2><small>From {cnt} vouchers</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Peak Hour</p><h2>7 PM - 9 PM</h2><small>Most users online</small></div>
    </div>
    <div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'>
      <div class='card'><div style='display:flex;justify-content:space-between'><h2 style='margin:0'>Data Usage - This Week</h2><button style='background:#1e293b;border:1px solid #334155'>This Week ▾</button></div><div style='display:flex;gap:18px;align-items:flex-end;height:170px;margin-top:20px;justify-content:space-between'>{bars}</div><p style='color:#94a3b8;font-size:12px'>🔴 Data used per day • Peak on Saturday</p></div>
      <div class='card'><h2 style='margin:0'>Device Split</h2><br><p>📱 Phones <b style='float:right'>82%</b></p><div style='background:#334155;height:10px;border-radius:10px'><div style='background:#e60000;height:10px;width:82%;border-radius:10px'></div></div><br><p>💻 Laptops <b style='float:right'>12%</b></p><div style='background:#334155;height:10px;border-radius:10px'><div style='background:#e60000;height:10px;width:12%;border-radius:10px'></div></div><br><p>📺 Smart TV / Other <b style='float:right'>6%</b></p><div style='background:#334155;height:10px;border-radius:10px'><div style='background:#e60000;height:10px;width:6%;border-radius:10px'></div></div><br><p style='color:#94a3b8;font-size:13px'>Most customers use phones - keep Daily & Weekly packages cheap.</p></div>
    </div>
    <br><div class='card'><h2 style='margin:0'>Top Packages</h2><p style='color:#94a3b8'>Which package sells most</p><table><thead><tr><th>Package</th><th>Sold</th><th>Revenue</th><th>Share</th></tr></thead><tbody>{top_rows}</tbody></table></div>
    <br><div style='display:grid;grid-template-columns:1fr 1fr;gap:12px'><div class='card red-top'><p style='color:#94a3b8'>Peak Hours</p><h2>7 PM - 9 PM</h2><p style='color:#94a3b8'>Evening = highest sales. Make sure router is ON.</p></div><div class='card red-top'><p style='color:#94a3b8'>Avg. Session</p><h2>2h 14m</h2><p style='color:#94a3b8'>Average time a customer stays online.</p></div></div>
    """
    return page(o,'analytics','Usage Analytics',body)

@app.route('/router')
def router():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    body=f"""
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:15px'>
      <div class='card red-top'><p style='color:#94a3b8'>Router Status</p><h2 style='color:#22c55e'>● ONLINE</h2><small>MikroTik Connected</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Connected Users</p><h2>{cnt}</h2><small>Active now</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Uptime</p><h2>12 Days</h2><small>No restart needed</small></div>
    </div>
    <div class='card'>
      <h2 style='margin:0'>📡 MikroTik Router</h2>
      <p style='color:#94a3b8'>IP: 192.168.88.1 &nbsp;|&nbsp; Model: hAP ax² &nbsp;|&nbsp; Hotspot: ON</p>
      <p>CPU: <b>32%</b> &nbsp; Memory: <b>41%</b> &nbsp; Data Usage: <b>278.29 GB</b></p>
      <br>
      <button>Restart Router</button>
      <button style='background:#1e293b;border:1px solid #334155;margin-left:8px'>Reboot Hotspot</button>
      <a href='/router/script'><button style='background:#1e293b;border:1px solid #334155;margin-left:8px'>🛠️ All Config Scripts</button></a>
    </div>
    <br>
    <div class='card'>
      <h2 style='margin:0'>Connected Devices</h2>
      <p style='color:#94a3b8'>Users currently on your WiFi</p>
      <table><thead><tr><th>Device</th><th>IP</th><th>Package</th><th>Status</th></tr></thead>
      <tbody>
        <tr><td>DEUSE - Phone</td><td>192.168.88.21</td><td>DAILY</td><td><span class='badge-green'>ONLINE</span></td></tr>
        <tr><td>ROSE - Phone</td><td>192.168.88.22</td><td>WEEKLY</td><td><span class='badge-green'>ONLINE</span></td></tr>
      </tbody></table>
    </div>
    <br><div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px'><div class='card red-top'><p style='color:#94a3b8'>PPPoE Clients</p><h2>0</h2><small>Home / Office monthly</small></div><div class='card red-top'><p style='color:#94a3b8'>Load Balance</p><h2>2 WAN</h2><small>PCC - MTN + Airtel</small></div><div class='card red-top'><p style='color:#94a3b8'>VLANs</p><h2>4</h2><small>10 Mgmt, 20 Hotspot, 30 PPPoE, 40 Guest</small></div></div>
    """
    return page(o,'router','Router',body)

@app.route('/router/script')
def router_script():
    o=current_owner()
    if not o: return redirect('/login')
    setup = """# ===== 1. RONCOM - MikroTik HOTSPOT SETUP - New Router =====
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
/ip service set winbox disabled=no
:put "RONCOM HOTSPOT SETUP DONE - Test test123 / test123" """
    autofix = """# ===== 2. RONCOM AUTO-FIX ALL - Use When WiFi Broken - Safe, No Delete Vouchers =====
:put "=== RONCOM Auto-Fix Started ==="
:do { /interface bridge add name=bridge-hotspot } on-error={ :put "Bridge OK" }
:do { /interface bridge port add bridge=bridge-hotspot interface=ether2 } on-error={}
:do { /interface bridge port add bridge=bridge-hotspot interface=ether3 } on-error={}
:do { /interface bridge port add bridge=bridge-hotspot interface=ether4 } on-error={}
:do { /interface bridge port add bridge=bridge-hotspot interface=ether5 } on-error={}
:do { /ip address add address=192.168.88.1/24 interface=bridge-hotspot network=192.168.88.0 } on-error={ :put "IP OK" }
:do { /ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200 } on-error={}
:do { /ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no } on-error={ /ip dhcp-server set [find name=roncom-dhcp] disabled=no }
:do { /ip dhcp-server network add address=192.168.88.0/24 gateway=192.168.88.1 dns-server=8.8.8.8,1.1.1.1 } on-error={}
 /ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes
:do { /ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade } on-error={ :put "NAT OK" }
:do { /ip hotspot profile add name=roncom-profile hotspot-address=192.168.88.1 login-by=http-chap,http-pap html-directory=hotspot use-radius=no } on-error={}
:do { /ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no } on-error={ /ip hotspot set [find name=roncom-hotspot] disabled=no }
:do { /ip hotspot user profile add name="3-HOURS" session-timeout=3h rate-limit="5M/5M" shared-users=1 } on-error={}
:do { /ip hotspot user profile add name="12-HOURS" session-timeout=12h rate-limit="8M/8M" shared-users=1 } on-error={}
:do { /ip hotspot user profile add name="DAILY" session-timeout=1d rate-limit="10M/10M" shared-users=1 } on-error={}
:do { /ip hotspot user profile add name="WEEKLY" session-timeout=7d rate-limit="10M/10M" shared-users=1 } on-error={}
:do { /ip hotspot walled-garden add dst-host=*.mtn.co.ug action=allow } on-error={}
:do { /ip hotspot walled-garden add dst-host=*.airtel.africa action=allow } on-error={}
:do { /user add name=roncom-api password=Roncom123! group=full } on-error={}
:do { /ip service set api disabled=no port=8728 } on-error={}
:do { /ip service set winbox disabled=no } on-error={}
# PPPoE Fix
:do { /ppp profile add name=roncom-pppoe local-address=10.10.10.1 remote-address=pppoe-pool dns-server=8.8.8.8,1.1.1.1 rate-limit="10M/10M" } on-error={}
:do { /ip pool add name=pppoe-pool ranges=10.10.10.10-10.10.10.200 } on-error={}
:do { /ppp aaa set use-radius=no } on-error={}
 /ip hotspot active remove [find]
 /ip hotspot cookie remove [find]
:put "=== RONCOM AUTO-FIX DONE - Test test123 ===" """
    pppoe = """# ===== 3. RONCOM PPPoE SERVER - Monthly Home / Office Clients =====
# WAN = ether1, LAN / PPPoE = ether2 (or bridge-pppoe)
# 1. Pool + Profile
/ip pool add name=pppoe-pool ranges=10.10.10.10-10.10.10.200
/ppp profile add name=roncom-pppoe local-address=10.10.10.1 remote-address=pppoe-pool dns-server=8.8.8.8,1.1.1.1 rate-limit="10M/10M" session-timeout=0
/ppp profile add name=roncom-pppoe-5M local-address=10.10.10.1 remote-address=pppoe-pool dns-server=8.8.8.8,1.1.1.1 rate-limit="5M/5M"
# 2. PPPoE Server on ether2
/interface pppoe-server server add service-name=roncom-pppoe interface=ether2 default-profile=roncom-pppoe disabled=no authentication=pap,chap
# 3. Clients - Add one per home
/ppp secret add name=home-deuse password=deuse123 profile=roncom-pppoe service=pppoe comment="DEUSE - DAILY 1000 - Monthly"
/ppp secret add name=home-rose password=rose123 profile=roncom-pppoe service=pppoe comment="ROSE - WEEKLY 6000 - Monthly"
# 4. NAT + DNS already in Setup. If PPPoE alone:
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade comment="PPPoE NAT"
# 5. Test: On customer router / Windows, create PPPoE dialer: User home-deuse / Pass deuse123
:put "PPPoE DONE - Add secrets for each monthly client" """
    loadbalance = """# ===== 4. RONCOM LOAD BALANCE - 2 WAN PCC - MTN + Airtel =====
# WAN1 = ether1 (MTN) Gateway 192.168.1.1, WAN2 = ether2 (Airtel) Gateway 192.168.2.1
# LAN = bridge-hotspot 192.168.88.1
# 1. WAN IPs - CHANGE to your ISP gateways
/ip address add address=192.168.1.2/24 interface=ether1 network=192.168.1.0 comment="WAN1 MTN"
/ip address add address=192.168.2.2/24 interface=ether2 network=192.168.2.0 comment="WAN2 Airtel"
# 2. Mangle - PCC 2/0 and 2/1
/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=WAN1_conn passthrough=yes comment="PCC WAN1"
/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=WAN2_conn passthrough=yes comment="PCC WAN2"
/ip firewall mangle add chain=prerouting connection-mark=WAN1_conn in-interface=bridge-hotspot action=mark-routing new-routing-mark=to_WAN1 passthrough=no
/ip firewall mangle add chain=prerouting connection-mark=WAN2_conn in-interface=bridge-hotspot action=mark-routing new-routing-mark=to_WAN2 passthrough=no
/ip firewall mangle add chain=output connection-mark=WAN1_conn action=mark-routing new-routing-mark=to_WAN1 passthrough=no
/ip firewall mangle add chain=output connection-mark=WAN2_conn action=mark-routing new-routing-mark=to_WAN2 passthrough=no
# 3. Routes
/ip route add dst-address=0.0.0.0/0 gateway=192.168.1.1 routing-mark=to_WAN1 check-gateway=ping distance=1 comment="WAN1 Route"
/ip route add dst-address=0.0.0.0/0 gateway=192.168.2.1 routing-mark=to_WAN2 check-gateway=ping distance=1 comment="WAN2 Route"
/ip route add dst-address=0.0.0.0/0 gateway=192.168.1.1 distance=1 check-gateway=ping comment="Default WAN1"
/ip route add dst-address=0.0.0.0/0 gateway=192.168.2.1 distance=2 check-gateway=ping comment="Failover WAN2"
# 4. NAT both WANs
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade comment="NAT WAN1"
/ip firewall nat add chain=srcnat out-interface=ether2 action=masquerade comment="NAT WAN2"
# 5. DNS
/ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes
:put "LOAD BALANCE DONE - If WAN1 dies, WAN2 takes over" """
    ruijie = """# ===== 5. RUIJIE GATEWAY + VLANs - For Ruijie EG + APs =====
# VLAN 10 = Management 192.168.10.0/24, VLAN 20 = Hotspot 192.168.88.0/24, VLAN 30 = PPPoE 10.10.10.0/24, VLAN 40 = Guest 192.168.40.0/24
# --- A. On MikroTik (if MikroTik is core, Ruijie is AP / Switch) ---
/interface vlan add name=vlan10-mgmt interface=bridge-hotspot vlan-id=10
/interface vlan add name=vlan20-hotspot interface=bridge-hotspot vlan-id=20
/interface vlan add name=vlan30-pppoe interface=bridge-hotspot vlan-id=30
/interface vlan add name=vlan40-guest interface=bridge-hotspot vlan-id=40
/ip address add address=192.168.10.1/24 interface=vlan10-mgmt network=192.168.10.0
/ip address add address=192.168.88.1/24 interface=vlan20-hotspot network=192.168.88.0
/ip address add address=10.10.10.1/24 interface=vlan30-pppoe network=10.10.10.0
/ip address add address=192.168.40.1/24 interface=vlan40-guest network=192.168.40.0
/ip pool add name=vlan40-pool ranges=192.168.40.10-192.168.40.200
/ip dhcp-server add name=dhcp-guest interface=vlan40-guest address-pool=vlan40-pool disabled=no
/ip dhcp-server network add address=192.168.40.0/24 gateway=192.168.40.1 dns-server=8.8.8.8
# Block Guest from Management + PPPoE
/ip firewall filter add chain=forward src-address=192.168.40.0/24 dst-address=192.168.10.0/24 action=drop comment="Guest cannot reach Mgmt"
/ip firewall filter add chain=forward src-address=192.168.40.0/24 dst-address=10.10.10.0/24 action=drop comment="Guest cannot reach PPPoE"
# --- B. On Ruijie Gateway / Switch - Paste in Ruijie CLI (enable) ---
# Ruijie> enable
# Ruijie# configure terminal
# Ruijie(config)# vlan 10
# Ruijie(config-vlan)# name Management
# Ruijie(config-vlan)# exit
# Ruijie(config)# vlan 20
# Ruijie(config-vlan)# name Hotspot
# Ruijie(config-vlan)# exit
# Ruijie(config)# vlan 30
# Ruijie(config-vlan)# name PPPoE
# Ruijie(config-vlan)# exit
# Ruijie(config)# vlan 40
# Ruijie(config-vlan)# name Guest
# Ruijie(config-vlan)# exit
# Ruijie(config)# interface gigabitEthernet 0/1
# Ruijie(config-if)# description UPLINK-TO-MIKROTIK-TRUNK
# Ruijie(config-if)# switchport mode trunk
# Ruijie(config-if)# switchport trunk allowed vlan 10,20,30,40
# Ruijie(config-if)# exit
# Ruijie(config)# interface gigabitEthernet 0/2
# Ruijie(config-if)# description AP-HOTSPOT
# Ruijie(config-if)# switchport mode trunk
# Ruijie(config-if)# switchport trunk allowed vlan 10,20
# Ruijie(config-if)# exit
# Ruijie(config)# interface gigabitEthernet 0/3
# Ruijie(config-if)# description GUEST-PORT
# Ruijie(config-if)# switchport mode access
# Ruijie(config-if)# switchport access vlan 40
# Ruijie(config-if)# exit
# Ruijie(config)# interface vlan 10
# Ruijie(config-if)# ip address 192.168.10.2 255.255.255.0
# Ruijie(config-if)# exit
# Ruijie(config)# ip route 0.0.0.0 0.0.0.0 192.168.10.1
# Ruijie# write
# --- C. In Ruijie Cloud App: Add Gateway -> Create VLANs 10/20/30/40 -> SSID RONCOM WiFi = VLAN 20, SSID RONCOM-Guest = VLAN 40 ---
:put "RUIJIE VLAN DONE" """
    omada = """# ===== 6. OMADA CONTROLLER - TP-Link EAP + ER605 / ER7206 =====
# Use this if you use TP-Link Omada, not MikroTik. No script to paste in router - do in Omada Controller.
# --- STEP 1: Install Omada ---
# Option A - Cloud: https://omada.tplinkcloud.com -> Create Account -> Add Controller
# Option B - Local: Download Omada Software Controller for Windows / Linux -> Install -> Open http://localhost:8043
# Option C - Hardware: Omada OC200 / OC300 - Plug LAN, open http://192.168.0.1
# --- STEP 2: Adopt Devices ---
# 1. Connect ER605 Gateway WAN1=MTN, WAN2=Airtel, LAN -> Switch -> EAPs
# 2. In Omada: Devices -> Pending -> Adopt All (Gateway + Switch + EAPs)
# 3. Site Name: RONCOM WiFi, Timezone: Africa/Kampala
# --- STEP 3: Networks / VLANs - Settings -> Wired Networks -> LAN ---
# LAN-Mgmt: 192.168.10.0/24 VLAN 10 - Management
# LAN-Hotspot: 192.168.88.0/24 VLAN 20 - Hotspot / Vouchers
# LAN-PPPoE: 10.10.10.0/24 VLAN 30 - PPPoE (if using MikroTik for PPPoE, keep as VLAN only)
# LAN-Guest: 192.168.40.0/24 VLAN 40 - Guest, Isolate ON
# --- STEP 4: Wireless - Settings -> Wireless Networks ---
# SSID 1: RONCOM WiFi - VLAN 20 - WPA2 - Portal: External Portal / Voucher
#   Portal URL: https://roncom-YOURID-wifi.onrender.com  (your RONCOM link)
#   Portal Auth: Voucher - Create vouchers in RONCOM Dashboard -> Vouchers
# SSID 2: RONCOM-Guest - VLAN 40 - Open - Portal: Click to Connect, Rate Limit 5M/5M
# SSID 3: RONCOM-Staff - VLAN 10 - WPA2 - Password: RoncomStaff123! - Hidden: No
# --- STEP 5: Load Balance - Settings -> Transmission -> Load Balancing ---
# Enable Load Balancing: ON, Mode: PCC / Weighted, WAN1 50% + WAN2 50%
# Failover: If WAN1 down -> All to WAN2, Check: Ping 8.8.8.8
# --- STEP 6: PPPoE in Omada (if ER605 is PPPoE server) ---
# Settings -> VPN -> PPPoE Server: Enable, IP Pool 10.10.10.10-10.10.10.200, DNS 8.8.8.8
# Add User: home-deuse / deuse123, home-rose / rose123
# --- STEP 7: Portal + Vouchers ---
# Settings -> Authentication -> Portal -> Voucher: Enable, Validity: Match RONCOM Packages
# 3-HOURS 500, 12-HOURS 1000, DAILY 1000, WEEKLY 6000
# --- STEP 8: Test ---
# 1. Phone connects to RONCOM WiFi -> Portal opens -> Enter RONCOM voucher code -> Online
# 2. Guest connects to RONCOM-Guest -> Click Connect -> Online, cannot see Management
# 3. Unplug WAN1 -> Internet still works on WAN2 (Load Balance / Failover)
# Backup: Settings -> Maintenance -> Backup -> Export - Save file!
:put "OMADA DONE - See steps above in Omada Controller" """
    body=f"""
    <p style='color:#94a3b8'>Same strength as XenFi — Check + Fix + Rebuild. Works on RouterOS v6 + v7, MikroTik, Ruijie, Omada. Copy 1 script at a time.</p>
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:15px'>
      <div class='card red-top'><p style='color:#94a3b8'>Hotspot + Auto-Fix</p><h2>✅ MikroTik</h2><small>If OFF, turns ON</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>PPPoE + Load Balance</p><h2>✅ 2 WAN</h2><small>Monthly + PCC</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Ruijie + Omada</p><h2>✅ VLANs</h2><small>10/20/30/40</small></div>
    </div>
    <div style='display:flex;gap:10px;flex-wrap:wrap;margin-bottom:15px'><a href='#s1'><button>1 Setup</button></a><a href='#s2'><button style='background:#1e293b;border:1px solid #334155'>2 Auto-Fix</button></a><a href='#s3'><button style='background:#1e293b;border:1px solid #334155'>3 PPPoE</button></a><a href='#s4'><button style='background:#1e293b;border:1px solid #334155'>4 Load Balance</button></a><a href='#s5'><button style='background:#1e293b;border:1px solid #334155'>5 Ruijie VLANs</button></a><a href='#s6'><button style='background:#1e293b;border:1px solid #334155'>6 Omada</button></a></div>
    <div class='card red-top' id='s1'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>📡 1. Hotspot Setup — New Router</h2><button onclick="copyScript('setupScript','setupMsg')">📋 Copy Setup</button></div><p id='setupMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>Use only once on new / reset MikroTik. Bridge + DHCP + Hotspot + Packages + API.</p><pre id='setupScript'>{setup}</pre></div>
    <br><div class='card red-top' id='s2'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>🛠️ 2. Auto-Fix ALL — WiFi Broken</h2><button onclick="copyScript('fixScript','fixMsg')">📋 Copy Auto-Fix</button></div><p id='fixMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>Checks + fixes everything. Does not delete vouchers. Includes PPPoE fix.</p><pre id='fixScript'>{autofix}</pre></div>
    <br><div class='card' id='s3'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>🏠 3. PPPoE Server — Monthly Homes</h2><button onclick="copyScript('pppoeScript','pppoeMsg')" style='background:#1e293b;border:1px solid #334155'>📋 Copy PPPoE</button></div><p id='pppoeMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>For home / office monthly clients. Add 1 secret per client. Pool 10.10.10.10-200.</p><pre id='pppoeScript'>{pppoe}</pre></div>
    <br><div class='card' id='s4'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>⚖️ 4. Load Balance — 2 WAN PCC</h2><button onclick="copyScript('lbScript','lbMsg')" style='background:#1e293b;border:1px solid #334155'>📋 Copy Load Balance</button></div><p id='lbMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>MTN ether1 + Airtel ether2. Change gateways to your ISPs. If 1 dies, other takes over.</p><pre id='lbScript'>{loadbalance}</pre></div>
    <br><div class='card' id='s5'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>🔀 5. Ruijie Gateway + VLANs</h2><button onclick="copyScript('ruijieScript','ruijieMsg')" style='background:#1e293b;border:1px solid #334155'>📋 Copy Ruijie</button></div><p id='ruijieMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>VLAN 10 Mgmt, 20 Hotspot, 30 PPPoE, 40 Guest. Top = MikroTik part, Bottom = Ruijie CLI + Cloud.</p><pre id='ruijieScript'>{ruijie}</pre></div>
    <br><div class='card' id='s6'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>📶 6. Omada Controller — TP-Link</h2><button onclick="copyScript('omadaScript','omadaMsg')" style='background:#1e293b;border:1px solid #334155'>📋 Copy Omada Guide</button></div><p id='omadaMsg' style='color:#22c55e'></p><p style='color:#94a3b8'>No paste-in-router script — do in Omada Controller / Cloud. Steps for VLANs, SSIDs, Portal, Load Balance, PPPoE.</p><pre id='omadaScript'>{omada}</pre></div>
    <br><div class='card'><h2 style='margin:0'>How To Use</h2><p style='color:#94a3b8'>1. Click Copy on 1 script &nbsp; 2. Winbox → New Terminal (MikroTik) / Ruijie CLI / Omada Controller &nbsp; 3. Paste → Enter &nbsp; 4. Wait 10 sec → Test with test123 / test123 (Hotspot) or home-deuse / deuse123 (PPPoE)</p><p style='color:#94a3b8'>Test: Hotspot <b style='color:white'>test123 / test123</b> — PPPoE <b style='color:white'>home-deuse / deuse123</b></p></div>
    """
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
        if 'dur_num' in request.form:
            dur = request.form.get('dur_num','0') + " " + request.form.get('dur_unit','Hours')
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],dur))
        else:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],request.form.get('duration','24 Hours')))
        d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    rows=""
    for i,p in enumerate(ps):
        data="5 GB" if "12-HOURS" in p['name'] else "Unlimited"; checked="" if i==1 else "checked"
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>{p['name']}</b></td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td>UGX 0</td><td>Unlimited</td><td>{data}</td><td><label class='sw'><input type='checkbox' {checked}><span></span></label></td><td><a href='/package/delete/{p['id']}' style='color:#f87171;text-decoration:none'>Delete</a></td></tr>"
    popup = "<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999;overflow-y:auto'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><div style='display:flex;justify-content:space-between'><h2 style='flex:1;text-align:center;margin:0'>Create Hotspot Package</h2><span onclick=\"document.getElementById('addForm').style.display='none'\" style='cursor:pointer;font-size:22px'>✕</span></div><form method='POST'><p>Package Name</p><input name='name' placeholder='eg. Daily' required><p>Package Duration</p><div style='display:flex;gap:10px'><input name='dur_num' type='number' placeholder='0' value='0' required><select name='dur_unit' style='width:130px'><option>Hours</option><option>Days</option><option>Weeks</option><option>Months</option></select></div><p>Price</p><input name='price' type='number' min='500' max='400000' placeholder='Min 500, Max 400000' required><small style='color:#94a3b8'>Minimum: UGX 500 • Maximum: UGX 400,000</small><br><br><button style='width:100%;padding:14px'>Create Package</button></form></div></div>"
    body=f"<p style='color:#94a3b8'>Create and manage your Hotspot packages and PPPoE subscription plans.</p><div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Filter packages...' style='flex:1' onkeyup='filterTable(this.value)'><button onclick=\"document.getElementById('addForm').style.display='block'\">+ Create Package</button><button onclick=\"tog('colMenu');event.stopPropagation()\" style='background:#1e293b;border:1px solid #334155'>Columns ▾</button></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Package Name</th><th>Price</th><th>Duration</th><th>Agent Commission</th><th>Speed Limit</th><th>Data Limit</th><th>Status</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount' style='color:#94a3b8'>0 of {len(ps)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div>{popup}"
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
        pkg = request.form.get('package','DAILY'); qty = int(request.form.get('qty','10') or 10); length = int(request.form.get('length','6') or 6); fmt = request.form.get('format','lower')
        pr = d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?", (pkg.split(' - ')[0], o['id'])).fetchone()
        chars='123456789' if fmt=='numbers' else 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789' if fmt=='upper' else 'abcdefghjkmnpqrstuvwxyz23456789' if fmt=='lower' else 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        for _ in range(qty):
            code = ''.join(random.choices(chars, k=length)); price = pr['price'] if pr else 1000
            d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,pkg,price,'PROVISIONED'))
        d.commit(); return redirect('/vouchers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#22c55e;font-weight:bold'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><span class='badge-grey'>PROVISIONED</span></td><td>{now}</td><td style='color:#22c55e'>{now}</td><td>Mobile Money Sale</td><td>N/A</td><td>{now}</td><td>...</td></tr>" for v in vs])
    opts="".join([f"<option>{p['name']} - {p['price']}</option>" for p in ps])
    popup="<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999;overflow-y:auto'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><div style='display:flex;justify-content:space-between'><h2 style='flex:1;text-align:center;margin:0'>Generate Vouchers</h2><span onclick=\"document.getElementById('addForm').style.display='none'\" style='cursor:pointer;font-size:22px'>✕</span></div><form method='POST'><p>Voucher Format</p><select name='format'><option value='lower'>Alphanumeric lowercase (0-9a-z)</option><option value='upper'>Alphanumeric uppercase (0-9A-Z)</option><option value='numbers'>Numbers only (0-9)</option><option value='both'>Alphanumeric mixed (0-9a-zA-Z)</option></select><p>Number to Generate</p><input name='qty' type='number' value='10' min='1' max='500'><p>Profile/Package</p><select name='package'>"+opts+"</select><p>Voucher Code Length</p><select name='length'><option value='6'>6 characters</option><option value='8'>8 characters</option><option value='10'>10 characters</option><option value='12'>12 characters</option></select><p>Note</p><input name='note' placeholder='Common notes for the batch (optional)'><br><div style='display:flex;gap:10px;justify-content:flex-end'><button type='button' onclick=\"document.getElementById('addForm').style.display='none'\" style='background:#1e293b;border:1px solid #334155'>Cancel</button><button>Generate Vouchers</button></div></form></div></div>"
    body=f"<div style='display:flex;gap:20px;color:#94a3b8;margin-bottom:15px'><b style='color:white'>All</b><span>Created by Admin</span><span>System Generated</span><span>Not Used</span><span>Expired</span><span>Trash</span></div><div style='display:flex;gap:10px;margin-bottom:15px;flex-wrap:wrap'><input placeholder='Search by username, note, ...' style='flex:1;min-width:200px' onkeyup='filterTable(this.value)'><button style='background:#1e293b;border:1px solid #334155;color:white'>Status</button><button style='background:#1e293b;border:1px solid #334155;color:white'>Package</button><button onclick=\"document.getElementById('addForm').style.display='block'\" style='margin-left:auto'>Generate</button><button style='background:#1e293b;border:1px solid #334155;color:white'>Export CSV</button></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Username</th><th>Package</th><th>Status</th><th>First Login</th><th>Expires On</th><th>Use Case</th><th>Note</th><th>Created On</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount' style='color:#94a3b8'>0 of {len(vs)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div>{popup}"
    return page(o,'vouchers','Vouchers',body)

@app.route('/users')
def users(): return redirect('/users/customers')
@app.route('/users/customers', methods=['GET','POST'])
def users_customers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],request.form['name']+" "+request.form['phone'],request.form.get('package','DAILY'),0,'CUSTOMER')); d.commit(); return redirect('/users/customers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? AND status='CUSTOMER' ORDER BY id DESC", (o['id'],)).fetchall()
    defaults=[("DEUSE KANKIRIHO","+256764593348"),("ROSE KANSIIMA","+256779086466"),("NYANSIO K.","+256782589661"),("ANITA K.","+256761891774"),("PHILIMON K.","+256764783801"),("AISHA K.","+256744681953"),("SAIDATI K.","+256763894059")]
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><div style='display:flex;gap:10px;align-items:center'><div style='width:44px;height:44px;border-radius:50%;background:#e2e8f0;color:#111;display:flex;align-items:center;justify-content:center;font-size:20px'>👤</div><div><b>{nm}</b><br><small style='color:#94a3b8'>{ph}</small></div></div></td><td>1</td></tr>" for nm,ph in defaults])
    for v in vs: rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><div style='display:flex;gap:10px;align-items:center'><div style='width:44px;height:44px;border-radius:50%;background:#e2e8f0;color:#111;display:flex;align-items:center;justify-content:center'>👤</div><div><b>{v['code']}</b></div></div></td><td>1</td></tr>"
    popup="<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999'><div style='background:#0f172a;max-width:420px;margin:20px auto;border-radius:16px;padding:20px'><h2 style='text-align:center'>New Customer</h2><form method='POST'><p>Name</p><input name='name' placeholder='Full Name' required><p>Phone</p><input name='phone' placeholder='+256...' required><p>Package</p><select name='package'><option>DAILY</option><option>WEEKLY</option><option>3-HOURS</option></select><br><div style='display:flex;gap:10px;justify-content:flex-end'><button type='button' onclick=\"document.getElementById('addForm').style.display='none'\" style='background:#1e293b;border:1px solid #334155'>Cancel</button><button>Create</button></div></form></div></div>"
    body=f"<div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Search by name, phone...' style='flex:1' onkeyup='filterTable(this.value)'><button onclick=\"document.getElementById('addForm').style.display='block'\">⊕ New User</button><button style='background:#1e293b;border:1px solid #334155;color:white'>⬇ Export</button></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Name</th><th>Cards</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {7+len(vs)} row(s) selected.</p>{popup}"
    return page(o,'users','Customers',body)
@app.route('/users/staff')
def users_staff():
    o=current_owner()
    if not o: return redirect('/login')
    body=f"<div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Search by name, phone...' style='flex:1' onkeyup='filterTable(this.value)'><button style='background:#1e293b;border:1px solid #334155;color:white'>⊕ Role</button><button>⊕ New User</button></div><table><thead><tr><th><input type='checkbox' style='width:auto'></th><th>Name</th></tr></thead><tbody id='ptable'><tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><div style='display:flex;gap:10px;align-items:center'><div style='width:44px;height:44px;border-radius:50%;background:#e60000;display:flex;align-items:center;justify-content:center'>R</div><div><b>{o['name']}</b><br><small style='color:#94a3b8'>{o['email']}</small></div></div></td></tr></tbody></table><p id='selCount'>0 of 1 row(s) selected.</p>"
    return page(o,'users','Staff',body)
@app.route('/users/roles')
def users_roles():
    o=current_owner()
    if not o: return redirect('/login')
    roles=[("Agent","2nd, 06 2024 - 15:49"),("Customer","16th, 06 2024 - 13:23"),("Customer Support","18th, 07 2024 - 16:57"),("Hotspot Admin","2nd, 06 2024 - 15:49"),("Super Admin","2nd, 06 2024 - 15:04"),("User","2nd, 06 2024 - 15:50")]
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td>{n}</td><td>{d}</td><td><span style='background:white;color:#111;padding:8px 12px;border-radius:8px'>🔑</span></td></tr>" for n,d in roles])
    body=f"<div style='display:flex;justify-content:flex-end;margin-bottom:15px'><button style='background:#334155;color:white'>+ Create Role</button></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Name</th><th>Created At</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of 6 row(s) selected.</p>"
    return page(o,'users','Role Management',body)

@app.route('/float')
def float_balance():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bal=int(tot*0.8)-int(disb)
    body=f"""
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px'>
      <div class='card red-top'><p style='color:#94a3b8'>Float Balance</p><h2 style='color:#e60000'>UGX {bal:,}</h2><small>Available for payouts • After withdrawals</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Total Sales</p><h2>UGX {int(tot):,}</h2><small>All time</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Total Withdrawn</p><h2>UGX {int(disb):,}</h2><small>Via Disbursements</small></div>
    </div><br>
    <div class='card'><h2 style='margin:0'>Float Overview</h2><p style='color:#94a3b8'>Your float is your available balance. Top up to keep selling when balance is low.</p><br><a href='/float/topup'><button>➕ Top Up Float</button></a> <a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>💸 Withdraw Now</button></a> <a href='/float/history'><button style='background:#1e293b;border:1px solid #334155'>View History</button></a></div>
    <br><div class='card'><h2 style='margin:0'>Quick Top Up</h2><div style='display:flex;gap:10px;margin-top:12px;flex-wrap:wrap'><button style='background:#1e293b;border:1px solid #334155'>UGX 10,000</button><button style='background:#1e293b;border:1px solid #334155'>UGX 50,000</button><button style='background:#1e293b;border:1px solid #334155'>UGX 100,000</button><button style='background:#1e293b;border:1px solid #334155'>UGX 500,000</button></div></div>
    """
    return page(o,'float','Float Balance',body)
@app.route('/float/topup', methods=['GET','POST'])
def float_topup():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bal=int(tot*0.8)-int(disb)
    msg=""
    if request.method=='POST':
        amt=int(request.form.get('amount','0') or 0)
        msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Top Up request of UGX {amt:,} received! Pay with Mobile Money to complete.</p>"
    body=f"""
    {msg}
    <div class='card red-top'><p style='color:#94a3b8'>Current Float Balance</p><h2 style='color:#e60000'>UGX {bal:,}</h2></div><br>
    <div class='card'><h2 style='margin:0'>Top Up Float</h2><p style='color:#94a3b8'>Add money to your float with Mobile Money</p>
    <form method='POST'><p>Amount (UGX)</p><input name='amount' type='number' min='1000' placeholder='e.g 50000' required>
    <p>Payment Method</p><select name='method'><option>MTN Mobile Money</option><option>Airtel Money</option><option>Bank Transfer</option></select>
    <p>Phone Number</p><input name='phone' placeholder='+256...' required><br><br><button style='width:100%;padding:14px'>Top Up Now →</button></form></div>
    """
    return page(o,'float','Top Up Float',body)
@app.route('/float/history')
def float_history():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 10", (o['id'],)).fetchall()
    ds=d.execute("SELECT * FROM disbursements WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    rows="".join([f"<tr><td>{now}</td><td style='color:#e60000'>+UGX {v['price']:,}</td><td>Voucher Sale - {v['code']}</td><td><span class='badge-green'>COMPLETED</span></td></tr>" for v in vs])
    rows+="".join([f"<tr><td>{x['created_at']}</td><td style='color:#f87171'>-UGX {x['amount']:,}</td><td>Withdrawal to {x['payee']} - {x['phone']}</td><td><span class='badge'>COMPLETED</span></td></tr>" for x in ds])
    if not rows: rows="<tr><td colspan='4' style='color:#94a3b8'>No float history yet.</td></tr>"
    body=f"<div class='card'><input placeholder='Search history...' style='margin-bottom:10px' onkeyup='filterTable(this.value)'><table><thead><tr><th>Date</th><th>Amount</th><th>Description</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table></div>"
    return page(o,'float','Float History',body)

@app.route('/sales')
def sales():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]; cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    net=int(tot); bal=int(net*0.8)-int(disb); today=int(net*0.15)
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 6", (o['id'],)).fetchall()
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    rows="".join([f"<tr><td style='color:#e60000;font-weight:bold'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b style='color:#e60000'>+UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>PAID</span></td></tr>" for v in vs])
    body=f"""
    <p style='color:#94a3b8;margin:0'>Dec 1, 2026 - Dec 18, 2026 • All your sales in one place</p>
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'>
      <div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>{cnt} Vouchers sold</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Voucher Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>From physical vouchers</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Balance</p><h2>UGX {bal:,}</h2><small style='color:#94a3b8'>Available to withdraw</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Today</p><h2>UGX {today:,}</h2><small style='color:#22c55e'>▲ Live today</small></div>
    </div>
    <div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>Sales Overview</h2><button style='background:#1e293b;border:1px solid #334155'>This Month ▾</button></div><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:15px'>{bars}</div><div style='display:flex;justify-content:space-between;color:#94a3b8;font-size:12px;margin-top:5px'><span>Dec 1</span><span>Dec 5</span><span>Dec 9</span><span>Dec 13</span><span>Dec 17</span></div><div style='display:flex;gap:15px;margin-top:10px;color:#94a3b8;font-size:12px'><span>🔴 Proceeds</span><span>🟡 Commission</span><span>🔴 Gross Revenue</span></div></div>
    <br><div class='card'><div style='display:flex;justify-content:space-between;align-items:center'><h2 style='margin:0'>Recent Voucher Sales</h2><a href='/sales/vouchers'><button style='background:#1e293b;border:1px solid #334155'>View All →</button></a></div><table style='margin-top:12px'><thead><tr><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>
    <br><div style='display:flex;gap:10px'><a href='/sales/vouchers'><button>Voucher Sales</button></a><a href='/transactions'><button style='background:#1e293b;border:1px solid #334155'>Transactions</button></a><a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>Disbursements</button></a></div>
    """
    return page(o,'sales','Sales Overview',body)
@app.route('/sales/vouchers')
def sales_vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall(); tot=sum([v['price'] for v in vs])
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#e60000;font-weight:bold'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b>UGX {v['price']:,}</b></td><td>Mobile Money</td><td>{now}</td><td><span class='badge'>PAID</span></td></tr>" for v in vs])
    body=f"<p style='color:#94a3b8'>Total: <b style='color:#e60000'>UGX {tot:,}</b> • {len(vs)} sales &nbsp;|&nbsp; <a href='/vouchers' style='color:#e60000'>Generate more vouchers →</a></p><div style='display:flex;gap:10px;margin:15px 0;flex-wrap:wrap'><input placeholder='Search by code, package...' style='flex:1;min-width:200px' onkeyup='filterTable(this.value)'><button style='background:#1e293b;border:1px solid #334155;color:white'>Status ▾</button><button style='background:#1e293b;border:1px solid #334155;color:white'>Package ▾</button><button style='margin-left:auto'>Export CSV</button></div><div class='card'><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Date</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div>"
    return page(o,'sales','Voucher Sales',body)
@app.route('/transactions')
def transactions():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall(); tot=sum([v['price'] for v in vs])
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td>{now}</td><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b style='color:#e60000'>+UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>COMPLETED</span></td></tr>" for v in vs])
    body=f"<p style='color:#94a3b8'>Total Sales: <b style='color:#e60000'>UGX {tot:,}</b> • {len(vs)} transactions</p><div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Search...' style='flex:1' onkeyup='filterTable(this.value)'><button>Export CSV</button></div><div class='card'><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Date</th><th>Customer / Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div>"
    return page(o,'trans','Transactions',body)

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
        amt=int(request.form.get('amount','0') or 0)
        phone=request.form.get('phone','').strip(); payee=request.form.get('payee','').strip() or o['name']; method=request.form.get('method','MTN Mobile Money')
        if amt<=0: err="Enter amount more than 0"
        elif amt>bal: err=f"Not enough balance! Available is UGX {bal:,} — you tried UGX {amt:,}"
        elif not phone: err="Enter phone / account"
        else:
            now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
            d.execute("INSERT INTO disbursements(owner_id,phone,payee,amount,method,status,created_at) VALUES(?,?,?,?,?,?,?)",(o['id'],phone,payee,amt,method,'COMPLETED',now)); d.commit()
            return redirect('/sales/disbursements?success=1')
    if request.args.get('success'): msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Withdrawal SUCCESS! Money sent. Balance updated.</p>"
    if err: msg=f"<p style='background:#e60000;padding:12px;border-radius:8px'>❌ {err}</p>"
    ds=d.execute("SELECT * FROM disbursements WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td>{x['created_at']}</td><td>{x['phone']}</td><td><b>{x['payee']}</b><br><small style='color:#94a3b8'>{x['method']}</small></td><td><b style='color:#f87171'>-UGX {x['amount']:,}</b></td><td><span class='badge-green'>{x['statusContinuing from where it stopped — paste this tail right after that last line to complete the file:

```python
</span></td><td><button style='background:#1e293b;border:1px solid #334155;padding:6px 12px' onclick="fillRecipient('{x['phone']}','{x['payee']}')">Repeat</button></td></tr>" for x in ds])
    if not rows: rows="<tr><td colspan='7' style='color:#94a3b8;text-align:center;padding:30px'>No disbursements yet. Click Disburse to withdraw your money.</td></tr>"
    recs=d.execute("SELECT DISTINCT phone, payee FROM disbursements WHERE owner_id=?", (o['id'],)).fetchall()
    rec_html="".join([f"<div style='display:flex;justify-content:space-between;align-items:center;padding:10px 0;border-bottom:1px solid #334155'><div><b>{r['payee']}</b><br><small style='color:#94a3b8'>{r['phone']}</small></div><button style='background:#1e293b;border:1px solid #334155;padding:6px 12px' onclick=\"fillRecipient('{r['phone']}','{r['payee']}')\">Use</button></div>" for r in recs]) or "<p style='color:#94a3b8'>No recipients yet. Your first withdrawal will save recipient here.</p>"
    body=f"""
    {msg}
    <div style='display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:12px'><p style='color:#94a3b8;margin:0'>Available balance</p><button onclick="document.getElementById('disForm').style.display='block'" style='margin-left:auto'>📤 Disburse</button><button style='background:#1e293b;border:1px solid #334155'>👥 Recipients</button><button style='background:#1e293b;border:1px solid #334155'>⬇ Export</button></div>
    <h2 style='margin:0'>UGX {bal:,} <span style='font-size:14px'>🇺🇬 UG</span></h2><small style='color:#94a3b8'>Total Disbursed: UGX {int(total_disb):,} • Total Sales: UGX {int(tot):,}</small>
    <div id='disForm' class='card red-top' style='margin-top:15px'><h2 style='margin:0'>💸 Disburse / Withdraw Money</h2><p style='color:#94a3b8'>Send money to Mobile Money / Bank. Balance will reduce instantly.</p>
    <form method='POST'><p>Payee Name</p><input id='disPayee' name='payee' placeholder='e.g Roncom Ug' value='{o['name']}' required>
    <p>Phone / Account</p><input id='disPhone' name='phone' placeholder='+256...' required>
    <p>Amount (UGX) — Max UGX {bal:,}</p><input name='amount' type='number' min='1000' max='{bal}' placeholder='e.g 40000' required>
    <p>Method</p><select name='method'><option>MTN Mobile Money</option><option>Airtel Money</option><option>Bank Transfer</option><option>Cash</option></select>
    <br><br><button style='width:100%;padding:14px'>✅ Confirm Disbursement → Send UGX</button></form>
    <p style='color:#94a3b8;font-size:12px'>⚠️ In live MTN MoMo, this will trigger real payout via MTN API. For now it records + deducts balance + shows COMPLETED.</p></div>
    <br><div style='display:grid;grid-template-columns:1.6fr 1fr;gap:12px'>
    <div class='card'><h2 style='margin:0'>Disbursements</h2><p style='color:#94a3b8'>Page 1 of 1 | {len(ds)} Rows</p>
    <table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Created On</th><th>Phone / Account</th><th>Payee</th><th>Amount</th><th>Status</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(ds)} row(s) selected.</p></div>
    <div class='card'><h2 style='margin:0'>👥 Recipients</h2><br>{rec_html}<br><hr style='border:1px solid #334155'><p style='color:#94a3b8;font-size:13px'><b style='color:white'>How withdrawal works:</b><br>1. Click Disburse<br>2. Enter phone + amount<br>3. Confirm<br>4. Balance reduces<br>5. History saved here</p></div>
    </div>
    """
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
    sold_code=""; sold_price=0; sold_pkg=""; sold_phone=""; sold_comm=0
    if request.method=='POST':
        pkg_name=request.form.get('package','DAILY'); phone=request.form.get('phone','')
        pkg=d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?", (pkg_name, o['id'])).fetchone()
        price=pkg['price'] if pkg else 1000
        code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', k=8))
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,f"{pkg_name} - Agent PoS",price,'PROVISIONED')); d.commit()
        sold_code=code; sold_price=price; sold_pkg=pkg_name; sold_phone=phone; sold_comm=int(price*0.1)
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=? AND package LIKE '%Agent PoS%'", (o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=? AND package LIKE '%Agent PoS%'", (o['id'],)).fetchone()[0]
    comm=int(tot*0.1)
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? AND package LIKE '%Agent PoS%' ORDER BY id DESC LIMIT 8", (o['id'],)).fetchall()
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    pkg_btns="".join([f"<button type='button' class='pkgBtn' onclick=\"pickPkg('{p['name']}',{p['price']})\" style='background:#1e293b;border:1px solid #334155;text-align:left;padding:14px'><b>{p['name']}</b><br><span style='color:#e60000;font-size:18px'>UGX {p['price']:,}</span><br><small style='color:#94a3b8'>{p['duration']} • Commission UGX {int(p['price']*0.1):,}</small></button>" for p in pkgs])
    success=""
    if sold_code:
        success=f"<div style='background:#22c55e;padding:18px;border-radius:12px;text-align:center;margin-bottom:15px'><h2 style='margin:0'>✅ SOLD! Give this code to customer</h2><h1 style='font-size:42px;letter-spacing:6px;margin:10px 0'>{sold_code}</h1><p style='margin:0'>{sold_pkg} • UGX {sold_price:,} • To: {sold_phone} • Your commission: UGX {sold_comm:,}</p><button onclick='window.print()' style='background:white;color:#111;margin-top:10px'>🖨️ Print Receipt</button></div>"
    rows="".join([f"<tr><td style='color:#e60000;font-weight:bold'>{v['code']}</td><td>{v['package'].replace(' - Agent PoS','')}</td><td>UGX {v['price']:,}</td><td>UGX {int(v['price']*0.1):,}</td><td>{now}</td><td><span class='badge-green'>SOLD</span></td></tr>" for v in vs])
    if not rows: rows="<tr><td colspan='6' style='color:#94a3b8'>No agent sales yet. Sell your first voucher above.</td></tr>"
    body=f"""
    {success}
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:15px'>
      <div class='card red-top'><p style='color:#94a3b8'>Agent Sales Today</p><h2>UGX {int(tot):,}</h2><small>{cnt} vouchers sold</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>My Commission</p><h2 style='color:#22c55e'>UGX {comm:,}</h2><small>10% per sale</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Float Balance</p><h2>UGX {int(d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]*0.8):,}</h2><small>Available</small></div>
    </div>
    <div style='display:grid;grid-template-columns:1.2fr 1fr;gap:12px'>
      <div class='card'><h2 style='margin:0'>🏪 Sell Voucher</h2><p style='color:#94a3b8'>1. Pick package &nbsp; 2. Enter phone &nbsp; 3. Sell</p>
      <p><b>Select Package:</b></p><div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>{pkg_btns}</div>
      <form method='POST' style='margin-top:15px'><input type='hidden' name='package' id='posPkg' value='{pkgs[0]['name'] if pkgs else 'DAILY'}'>
      <p>Customer Phone</p><input name='phone' placeholder='+256...' required>
      <p>Payment</p><select name='payment'><option>Cash</option><option>MTN Mobile Money</option><option>Airtel Money</option></select>
      <p>Price: <b id='posPrice' style='color:#e60000;font-size:20px'>UGX {pkgs[0]['price']:,}</b></p>
      <button style='width:100%;padding:16px;font-size:16px'>💰 SELL NOW → Generate Code</button></form></div>
      <div class='card'><h2 style='margin:0'>Recent Agent Sales</h2><p style='color:#94a3b8'>{cnt} sales</p><table><thead><tr><th>Code</th><th>Package</th><th>Price</th><th>Comm.</th></tr></thead><tbody>{''.join([f"<tr><td style='color:#e60000'>{v['code']}</td><td>{v['package'].replace(' - Agent PoS','')}</td><td>UGX {v['price']:,}</td><td>UGX {int(v['price']*0.1):,}</td></tr>" for v in vs]) if vs else "<tr><td colspan='4' style='color:#94a3b8'>No sales yet</td></tr>"}</tbody></table><br><a href='/vouchers'><button style='background:#1e293b;border:1px solid #334155;width:100%'>View All Vouchers →</button></a></div>
    </div>
    <br><div class='card'><h2 style='margin:0'>All Agent Sales</h2><table style='margin-top:10px'><thead><tr><th>Code</th><th>Package</th><th>Price</th><th>Commission</th><th>Date</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>
    """
    return page(o,'pos','Agent PoS',body)

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
