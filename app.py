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
.wrap{display:flex}.side{width:240px;background:#111c33;padding:16px;min-height:100vh;position:fixed;overflow-y:auto;border-right:1px solid #1e293b}
.side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px 10px;border-radius:8px;font-size:14px}
.side a:hover,.side a.on{background:#e60000;color:white}
.drop{cursor:pointer;display:flex;justify-content:space-between;color:#cbd5e1;padding:10px;border-radius:8px;font-size:14px}
.drop:hover{background:#1e293b}
.main{flex:1;padding:20px;margin-left:240px}.top{display:flex;justify-content:space-between;align-items:center;position:relative}
table{width:100%;border-collapse:collapse}th,td{padding:13px;text-align:left;border-bottom:1px solid #1e293b;font-size:14px}th{color:#94a3b8;font-weight:normal}
tr.sel{background:#1e293b!important}button{background:#e60000;color:white;border:0;padding:10px 16px;border-radius:8px;font-weight:bold;cursor:pointer}
input,select{padding:11px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white;width:100%;margin:6px 0}
.menu{display:none;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;z-index:99}
.card{background:#1e293b;border-radius:14px;padding:18px;border:1px solid #334155}.red-top{border-top:4px solid #e60000!important}
.badge{background:#e60000;color:white;padding:4px 12px;border-radius:20px;font-size:12px}.badge-green{background:#22c55e;color:white;padding:4px 10px;border-radius:20px;font-size:12px}
.badge-grey{background:#e2e8f0;color:#111;padding:4px 10px;border-radius:20px;font-size:12px}
.pgbtn{background:#1e293b!important;color:#94a3b8!important;border:1px solid #334155!important}
.sw{position:relative;display:inline-block;width:44px;height:24px}.sw input{opacity:0;width:0;height:0}.sw span{position:absolute;inset:0;background:#334155;border-radius:20px}
.sw span:before{content:'';position:absolute;width:18px;height:18px;background:#94a3b8;border-radius:50%;top:3px;left:3px}
.sw input:checked+span{background:#e2e8f0}.sw input:checked+span:before{left:23px;background:#0f172a}
.bar{width:28px;background:#e60000;border-radius:4px 4px 0 0}
@media(max-width:700px){.side{display:none}.main{margin-left:0}}
</style>"""

BASE_JS = """<script>
function tog(id){var t=document.getElementById(id);var was=t.style.display=='block';['profileMenu','themeMenu','colMenu','salesDrop','usersDrop','floatDrop'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'});t.style.display=was?'none':'block';if(event)event.stopPropagation()}
document.addEventListener('click',function(){['profileMenu','themeMenu','colMenu'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'})})
function updateSel(){var cks=document.querySelectorAll('.rowck');var n=0;cks.forEach(function(c){var tr=c.closest('tr');if(c.checked){n++;if(tr)tr.classList.add('sel')}else{if(tr)tr.classList.remove('sel')}});var e=document.getElementById('selCount');if(e)e.innerText=n+' of '+cks.length+' row(s) selected.'}
function selectAll(el){document.querySelectorAll('.rowck').forEach(function(c){c.checked=el.checked});updateSel()}
function filterTable(q){var qq=q.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){r.style.display=r.innerText.toLowerCase().includes(qq)?'':'none'})}
</script>"""

def sidebar(o, active=""):
    def a(path, label, key):
        cls = "on" if active == key else ""
        return f"<a href='{path}' class='{cls}'>{label}</a>"
    sales = "<div class='drop' onclick=\"tog('salesDrop')\">💰 Sales <span>▾</span></div><div id='salesDrop' style='display:none'><a href='/sales' style='padding-left:26px'>📊 Overview</a><a href='/sales/vouchers' style='padding-left:26px'>🎟️ Voucher Sales</a><a href='/transactions' style='padding-left:26px'>💸 Transactions</a></div>"
    users = "<div class='drop' onclick=\"tog('usersDrop')\">👥 Users <span>▾</span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:26px'>Staff</a><a href='/users/customers' style='padding-left:26px'>Customers</a><a href='/users/roles' style='padding-left:26px'>Roles</a></div>"
    floatm = "<div class='drop' onclick=\"tog('floatDrop')\">💳 Float <span>▾</span></div><div id='floatDrop' style='display:none'><a href='/float' style='padding-left:26px'>💰 Float Balance</a><a href='/float/topup' style='padding-left:26px'>➕ Top Up Float</a><a href='/float/history' style='padding-left:26px'>📜 History</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/dashboard','📊 Usage Analytics','analytics')}{a('/dashboard','🛟 Support Hub','support')}{sales}{floatm}{users}{a('/packages','📦 Packages','packages')}{a('/transactions','💸 Transactions','trans')}{a('/dashboard','🧾 Disbursements','disb')}{a('/dashboard','🏪 Agent PoS','pos')}{a('/vouchers','🎟️ Vouchers','vouchers')}{a('/dashboard','🌐 Remote Access','remote')}{a('/dashboard','⚙️ Settings ▾','settings')}</div>"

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
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>🔴 RONCOM WiFi</h1><h2>Register</h2><form method='POST'><input name='name' placeholder='Full Name' required><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Register</button></form><p><a href='/login' style='color:white'>Login</a></p></div></body></html>"

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM owners WHERE email=? AND password=?", (request.form['email'],request.form['password'])).fetchone()
        if u: session['owner_id']=u['id']; return redirect('/dashboard')
        return "Wrong login <a href='/login'>Back</a>"
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px}input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white}button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px;font-weight:bold}</style></head><body><div style='max-width:400px;margin:60px auto'><h1>🔴 RONCOM WiFi</h1><h2>Login</h2><form method='POST'><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Login</button></form><p><a href='/register' style='color:white'>Register</a></p></div></body></html>"

@app.route('/logout')
def logout(): session.clear(); return redirect('/login')
@app.route('/account')
def account():
    o=current_owner()
    if not o: return redirect('/login')
    return page(o,'',"Account",f"<div class='card'><p><b>Name:</b> {o['name']}</p><p><b>Email:</b> {o['email']}</p><a href='/dashboard'><button>Back</button></a></div>")

# ===== DASHBOARD - LOCKED =====
@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    net=int(tot) if tot else 0; bal=int(net*0.8)
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 4", (o['id'],)).fetchall()
    sales=""; names=["ROMINATE TUSHABOMWE","4f3kg","DEUSE KANKIRIHO","AGATHA BASIIMA"]; times=["16 minutes ago","29 minutes ago","1 hour ago","1 hour ago"]
    for i,v in enumerate(vs):
        nm=names[i] if i<len(names) else "User "+v['code']; tm=times[i] if i<len(times) else "Recently"
        extra="Printed Voucher • " if i==1 else ""
        sales+=f"<div style='display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #334155'><div style='width:36px;height:36px;border-radius:50%;background:#334155;display:flex;align-items:center;justify-content:center'>👤</div><div style='flex:1'><b>{nm}</b><br><small style='color:#94a3b8'>{extra}{tm}</small></div><b style='color:#e60000'>+UGX {v['price']:,}</b></div>"
    if not sales: sales="<p style='color:#94a3b8'>No sales yet. Generate vouchers to see sales here.</p>"
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    body=f"<div style='display:flex;justify-content:space-between'><p style='color:#94a3b8;margin:0'>Dec 1, 2026 - Dec 18, 2026</p></div><div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>{cnt} Vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Vouchers Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>From physical vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Balance</p><h2>UGX {bal:,}</h2><small style='color:#94a3b8'>Net balance</small></div><div class='card red-top'><p style='color:#94a3b8'>System Insights</p><div style='display:flex;gap:15px'><div><b>{cnt}</b><br><small style='color:#94a3b8'>Active</small></div><div><b>32%</b><br><small style='color:#94a3b8'>CPU</small></div><div><b>278.29 GB</b><br><small style='color:#94a3b8'>Data</small></div></div></div></div><div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'><div class='card'><h2 style='margin:0'>Overview</h2><small style='color:#94a3b8'>Totals</small><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:20px'>{bars}</div><div style='display:flex;justify-content:space-between;color:#94a3b8;font-size:12px;margin-top:5px'><span>Dec 1</span><span>Dec 5</span><span>Dec 9</span><span>Dec 13</span><span>Dec 17</span></div></div><div class='card'><h2 style='margin:0'>Recent Sales</h2><small style='color:#94a3b8'>You made {cnt} sales today.</small>{sales}<p style='color:#94a3b8;font-size:12px'>Showing {min(cnt,4)} recent sales</p></div></div><br><a href='/packages'><button>Manage Packages</button></a> <a href='/vouchers'><button style='background:#1e293b;border:1px solid #334155'>Vouchers</button></a>"
    return page(o,'dash','Dashboard',body)

# ===== ROUTER - LOCKED =====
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
      <button style='background:#1e293b;border:1px solid #334155;margin-left:8px'>Check Connection</button>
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
    """
    return page(o,'router','Router',body)

# ===== PACKAGES - LOCKED =====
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

# ===== VOUCHERS - LOCKED =====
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

# ===== USERS - LOCKED =====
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

# ===== SALES - LOCKED =====
@app.route('/sales')
def sales():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]; cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 5", (o['id'],)).fetchall()
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    rows="".join([f"<tr><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b style='color:#e60000'>+UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>PAID</span></td></tr>" for v in vs])
    body=f"<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px'><div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {int(tot):,}</h2><small>{cnt} Vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Voucher Sales</p><h2>UGX {int(tot):,}</h2><small>Physical vouchers</small></div><div class='card red-top'><p style='color:#94a3b8'>Balance</p><h2>UGX {int(int(tot)*0.8):,}</h2><small>Available</small></div></div><br><div class='card'><h2>Sales Overview</h2><div style='display:flex;gap:8px;align-items:flex-end;height:150px;margin-top:15px'>{bars}</div></div><br><div class='card'><h2>Recent Voucher Sales</h2><table><thead><tr><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>"
    return page(o,'sales','Sales Overview',body)
@app.route('/sales/vouchers')
def sales_vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall(); tot=sum([v['price'] for v in vs])
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b>UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>PAID</span></td></tr>" for v in vs])
    body=f"<p style='color:#94a3b8'>Total: <b style='color:#e60000'>UGX {tot:,}</b> • {len(vs)} sales</p><div class='card'><input placeholder='Search...' style='margin-bottom:10px' onkeyup='filterTable(this.value)'><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p></div>"
    return page(o,'sales','Voucher Sales',body)
@app.route('/transactions')
def transactions():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall(); tot=sum([v['price'] for v in vs])
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td>{now}</td><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b style='color:#e60000'>+UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>COMPLETED</span></td></tr>" for v in vs])
    body=f"<p style='color:#94a3b8'>Total: <b style='color:#e60000'>UGX {tot:,}</b> • {len(vs)} transactions</p><div class='card'><input placeholder='Search...' style='margin-bottom:10px' onkeyup='filterTable(this.value)'><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Date</th><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p></div>"
    return page(o,'trans','Transactions',body)

# ===== FLOAT - NEW, ADDED ONLY THIS =====
@app.route('/float')
def float_balance():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bal=int(tot*0.8); avail=int(tot*0.8); used=int(tot*0.2)
    body=f"""
    <div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px'>
      <div class='card red-top'><p style='color:#94a3b8'>Float Balance</p><h2 style='color:#e60000'>UGX {bal:,}</h2><small>Available for payouts</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Total Sales</p><h2>UGX {int(tot):,}</h2><small>All time</small></div>
      <div class='card red-top'><p style='color:#94a3b8'>Used / Commission</p><h2>UGX {used:,}</h2><small>20% commission</small></div>
    </div><br>
    <div class='card'><h2 style='margin:0'>Float Overview</h2><p style='color:#94a3b8'>Your float is your available balance. Top up to keep selling when balance is low.</p><br><a href='/float/topup'><button>➕ Top Up Float</button></a> <a href='/float/history'><button style='background:#1e293b;border:1px solid #334155'>View History</button></a></div>
    <br><div class='card'><h2 style='margin:0'>Quick Top Up</h2><div style='display:flex;gap:10px;margin-top:12px;flex-wrap:wrap'><button style='background:#1e293b;border:1px solid #334155'>UGX 10,000</button><button style='background:#1e293b;border:1px solid #334155'>UGX 50,000</button><button style='background:#1e293b;border:1px solid #334155'>UGX 100,000</button><button style='background:#1e293b;border:1px solid #334155'>UGX 500,000</button></div></div>
    """
    return page(o,'float','Float Balance',body)

@app.route('/float/topup', methods=['GET','POST'])
def float_topup():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]; bal=int(tot*0.8)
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
    now=datetime.datetime.now().strftime("%d %b %Y %H:%M")
    rows="".join([f"<tr><td>{now}</td><td style='color:#e60000'>+UGX {v['price']:,}</td><td>Voucher Sale - {v['code']}</td><td><span class='badge-green'>COMPLETED</span></td></tr>" for v in vs])
    if not rows: rows="<tr><td colspan='4' style='color:#94a3b8'>No float history yet.</td></tr>"
    body=f"<div class='card'><input placeholder='Search history...' style='margin-bottom:10px' onkeyup='filterTable(this.value)'><table><thead><tr><th>Date</th><th>Amount</th><th>Description</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table></div>"
    return page(o,'float','Float History',body)

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
