import sqlite3, os, random, string, datetime
from flask import Flask, request, redirect, session, g
app = Flask(__name__)
app.secret_key = "roncom-secret-2026"
DB = "roncom.db"

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close_db(e):
    d=g.pop('db',None)
    if d: d.close()
def init_db():
    d=sqlite3.connect(DB)
    d.execute("CREATE TABLE IF NOT EXISTS owners (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE, password TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS vouchers (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, code TEXT, package TEXT, price INTEGER, created_at TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS packages (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, name TEXT, price INTEGER, duration TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS staff (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, name TEXT, role TEXT, phone TEXT, email TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, name TEXT, phone TEXT, package TEXT, status TEXT)")
    d.commit(); d.close()
init_db()
def current_owner():
    if 'owner_id' not in session: return None
    return db().execute("SELECT * FROM owners WHERE id=?", (session['owner_id'],)).fetchone()

BASE_CSS="""<style>
*{box-sizing:border-box}body{margin:0;background:#0f172a;color:white;font-family:Arial,sans-serif}
.wrap{display:flex;min-height:100vh}.side{width:250px;background:#111c33;padding:20px;position:fixed;height:100vh;overflow-y:auto;border-right:1px solid #1e293b}
.side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px 10px;border-radius:8px;margin:2px 0;font-size:14px}
.side a:hover,.side a.on{background:#e60000;color:white}
.main{margin-left:250px;flex:1;padding:22px}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}
.card{background:#1e293b;padding:20px;border-radius:14px;border:1px solid #334155}table{width:100%;border-collapse:collapse;background:#1e293b;border-radius:12px;overflow:hidden}
th,td{padding:12px;text-align:left;border-bottom:1px solid #334155}th{color:#94a3b8;font-size:12px;text-transform:uppercase}
input,select{padding:11px;border-radius:9px;border:1px solid #334155;background:#0f172a;color:white;width:100%}
button{padding:11px 18px;border-radius:9px;border:none;background:#e60000;color:white;cursor:pointer;font-weight:bold}
.pgbtn{background:#1e293b!important;border:1px solid #334155!important}
.red-card{border-top:4px solid #e60000!important}.badge{background:#e60000;color:white;padding:4px 12px;border-radius:20px;font-size:12px}
.badge-green{background:#22c55e;color:white;padding:4px 12px;border-radius:20px;font-size:12px}
.bar{width:30px;background:#e60000;border-radius:6px 6px 0 0}.drop{cursor:pointer;display:flex;justify-content:space-between;color:#cbd5e1;padding:10px;border-radius:8px}
@media(max-width:768px){.side{display:none}.main{margin-left:0}}
</style>"""
BASE_JS="""<script>
function updateSel(){var c=document.querySelectorAll('.rowck:checked').length;var t=document.querySelectorAll('.rowck').length;var e=document.getElementById('selCount');if(e)e.innerText=c+' of '+t+' row(s) selected.'}
function selectAll(s){document.querySelectorAll('.rowck').forEach(function(c){c.checked=s.checked});updateSel()}
function tog(id){var e=document.getElementById(id);e.style.display=e.style.display=='block'?'none':'block'}
</script>"""

def sidebar(o,active=""):
    def a(p,l,k):
        c="on" if active==k else ""
        return f"<a href='{p}' class='{c}'>{l}</a>"
    sales="<div class='drop' onclick=\"tog('salesDrop')\">💰 Sales <span>▾</span></div><div id='salesDrop' style='display:none'><a href='/sales' style='padding-left:26px'>📊 Overview</a><a href='/sales/vouchers' style='padding-left:26px'>🎟️ Voucher Sales</a><a href='/transactions' style='padding-left:26px'>💸 Transactions</a><a href='/sales/disbursements' style='padding-left:26px'>🧾 Disbursements</a></div>"
    users="<div class='drop' onclick=\"tog('usersDrop')\">👥 Users <span>▾</span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:26px'>Staff</a><a href='/users/customers' style='padding-left:26px'>Customers</a><a href='/users/roles' style='padding-left:26px'>Roles</a></div>"
    floatm="<div class='drop' onclick=\"tog('floatDrop')\">💳 Float <span>▾</span></div><div id='floatDrop' style='display:none'><a href='/dashboard' style='padding-left:26px'>Float Balance</a><a href='/dashboard' style='padding-left:26px'>Top Up Float</a></div>"
    sett="<div class='drop' onclick=\"tog('setDrop')\">⚙️ Settings <span>▾</span></div><div id='setDrop' style='display:none'><a href='/dashboard' style='padding-left:26px'>Profile</a><a href='/dashboard' style='padding-left:26px'>WiFi Settings</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:21px;margin-bottom:22px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/dashboard','📊 Usage Analytics','analytics')}{a('/dashboard','🛟 Support Hub','support')}{sales}{floatm}{users}{a('/packages','📦 Packages','packages')}{a('/transactions','💸 Transactions','trans')}{a('/dashboard','🏪 Agent PoS','pos')}{a('/vouchers','🎟️ Vouchers','vouchers')}{a('/dashboard','🌐 Remote Access','remote')}{sett}</div>"
def topbar(o):
    return f"<div class='top'><div><b>🔴 RONCOM WiFi</b> <span style='color:#94a3b8'>| {o['email']}</span></div><div><span style='background:#1e293b;padding:8px 12px;border-radius:20px'>● Online</span> <a href='/logout' style='color:white;text-decoration:none;background:#e60000;padding:8px 14px;border-radius:8px;margin-left:8px'>Logout</a></div></div>"
def page(o,active,title,body):
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,active)}<div class='main'>{topbar(o)}<h1 style='margin:0 0 5px'>{title}</h1>{body}</div></div></body></html>"

@app.route('/')
def home(): return redirect('/login')
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM owners WHERE email=? AND password=?", (request.form['email'],request.form['password'])).fetchone()
        if u: session['owner_id']=u['id']; return redirect('/dashboard')
        return "Wrong email/password <a href='/login'>Back</a>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body><div style='max-width:420px;margin:80px auto'><div class='card' style='border-top:4px solid #e60000;text-align:center'><h1>🔴 RONCOM WiFi</h1><p style='color:#94a3b8'>Welcome back. Login to your dashboard</p><form method='POST' style='text-align:left'><input name='email' placeholder='Email' required><br><br><input name='password' type='password' placeholder='Password' required><br><br><button style='width:100%'>Login →</button></form><p><a href='/register' style='color:#e60000'>Create account</a></p></div></div></body></html>"
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        try: db().execute("INSERT INTO owners (email,password) VALUES (?,?)", (request.form['email'],request.form['password'])); db().commit()
        except: return "Email already used <a href='/register'>Back</a>"
        return redirect('/login')
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body><div style='max-width:420px;margin:80px auto'><div class='card' style='border-top:4px solid #e60000'><h1>🔴 RONCOM WiFi</h1><form method='POST'><input name='email' placeholder='Email' required><br><br><input name='password' type='password' placeholder='Password' required><br><br><button style='width:100%'>Create Account</button></form></div></div></body></html>"
@app.route('/logout')
def logout(): session.clear(); return redirect('/login')

@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]; cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [10,12,8,15,20,35,42,30,45,50,55,60]])
    body=f"<p style='color:#94a3b8'>Welcome back, here's what's happening today.</p><div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card red-card'><p style='color:#94a3b8'>Total Revenue</p><h2>UGX {int(tot):,}</h2><small style='color:#22c55e'>▲ Live</small></div><div class='card red-card'><p style='color:#94a3b8'>Vouchers Sold</p><h2>{cnt}</h2><small>All time</small></div><div class='card red-card'><p style='color:#94a3b8'>Active Users</p><h2>{cnt}</h2><small>Online now</small></div><div class='card red-card'><p style='color:#94a3b8'>Balance</p><h2>UGX {int(int(tot)*0.8):,}</h2><small>Available</small></div></div><div class='card'><div style='display:flex;justify-content:space-between'><h2>Revenue Overview</h2><button style='background:#1e293b;border:1px solid #334155'>This Month ▾</button></div><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:15px'>{bars}</div><div style='display:flex;justify-content:space-between;color:#94a3b8;font-size:12px'><span>Dec 1</span><span>Dec 6</span><span>Dec 11</span><span>Dec 16</span></div></div>"
    return page(o,'dash','Dashboard',body)

@app.route('/router')
def router():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card red-card'><h2>📡 MikroTik Router</h2><p><span class='badge-green'>● ONLINE</span> &nbsp; 192.168.88.1 &nbsp; Uptime: 12 days</p><p style='color:#94a3b8'>CPU 24% • Memory 41% • Connected Users: 12</p><br><button>Restart Router</button> <button style='background:#1e293b;border:1px solid #334155'>Reboot Hotspot</button></div>"
    return page(o,'router','Router',body)

@app.route('/packages',methods=['GET','POST'])
def packages():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST': d.execute("INSERT INTO packages (owner_id,name,price,duration) VALUES (?,?,?,?)", (o['id'],request.form['name'],int(request.form['price']),request.form['duration'])); d.commit(); return redirect('/packages')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    if not pkgs:
        for n,p,du in [("Daily",2000,"24 Hours"),("Weekly",10000,"7 Days"),("Monthly",30000,"30 Days")]: d.execute("INSERT INTO packages (owner_id,name,price,duration) VALUES (?,?,?,?)", (o['id'],n,p,du)); d.commit()
        pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    cards="".join([f"<div class='card red-card'><h3>{p['name']}</h3><h1 style='color:#e60000'>UGX {p['price']:,}</h1><p style='color:#94a3b8'>{p['duration']}</p><span class='badge'>ACTIVE</span></div>" for p in pkgs])
    rows="".join([f"<tr><td>{p['name']}</td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td><span class='badge'>ACTIVE</span></td></tr>" for p in pkgs])
    body=f"<div style='display:flex;gap:10px;margin-bottom:15px'><button onclick=\"document.getElementById('addPkg').style.display='block'\">+ Add Package</button></div><div id='addPkg' style='display:none' class='card'><form method='POST' style='display:flex;gap:10px;flex-wrap:wrap'><input name='name' placeholder='Name e.g Daily' style='flex:1' required><input name='price' type='number' placeholder='Price UGX' style='flex:1' required><input name='duration' placeholder='Duration e.g 24 Hours' style='flex:1' required><button>Save Package</button></form></div><div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin:15px 0'>{cards}</div><div class='card'><table><thead><tr><th>Name</th><th>Price</th><th>Duration</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>"
    return page(o,'packages','Packages',body)

@app.route('/vouchers',methods=['GET','POST'])
def vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?", (request.form['package_id'],o['id'])).fetchone()
        code=''.join(random.choices(string.ascii_uppercase+string.digits,k=8))
        d.execute("INSERT INTO vouchers (owner_id,code,package,price,created_at) VALUES (?,?,?,?,?)", (o['id'],code,f"{pkg['name']} - {pkg['duration']}",pkg['price'],datetime.datetime.now().strftime("%d %b %Y %H:%M"))); d.commit(); return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']:,}</option>" for p in pkgs])
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#e60000;font-weight:bold'>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td><td>{v['created_at']}</td><td><span class='badge'>ACTIVE</span></td></tr>" for v in vs])
    body=f"<div class='card red-card'><h2>Generate Voucher</h2><form method='POST' style='display:flex;gap:10px'><select name='package_id' style='flex:1'>{opts}</select><button>Generate Voucher</button></form></div><br><div class='card'><div style='display:flex;gap:10px;margin-bottom:12px'><input placeholder='Search by code...' style='flex:1' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){{r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'}})\"><button style='background:#1e293b;border:1px solid #334155'>Export CSV</button></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Code</th><th>Package</th><th>Price</th><th>Created</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div>"
    return page(o,'vouchers','Vouchers',body)

@app.route('/users/staff',methods=['GET','POST'])
def users_staff():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST': d.execute("INSERT INTO staff (owner_id,name,role,phone,email) VALUES (?,?,?,?,?)", (o['id'],request.form['name'],request.form['role'],request.form['phone'],request.form['email'])); d.commit(); return redirect('/users/staff')
    rows=d.execute("SELECT * FROM staff WHERE owner_id=?", (o['id'],)).fetchall()
    tr="".join([f"<tr><td>{s['name']}</td><td>{s['role']}</td><td>{s['phone']}</td><td>{s['email']}</td><td><span class='badge'>ACTIVE</span></td></tr>" for s in rows])
    body=f"<div class='card red-card'><h2>Add Staff</h2><form method='POST' style='display:grid;grid-template-columns:1fr 1fr;gap:10px'><input name='name' placeholder='Full Name' required><input name='role' placeholder='Role e.g Cashier' required><input name='phone' placeholder='Phone'><input name='email' placeholder='Email'><button style='grid-column:span 2'>Add Staff</button></form></div><br><div class='card'><table><thead><tr><th>Name</th><th>Role</th><th>Phone</th><th>Email</th><th>Status</th></tr></thead><tbody>{tr}</tbody></table></div>"
    return page(o,'users','Staff',body)
@app.route('/users/customers',methods=['GET','POST'])
def users_customers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST': d.execute("INSERT INTO customers (owner_id,name,phone,package,status) VALUES (?,?,?,?,?)", (o['id'],request.form['name'],request.form['phone'],request.form['package'],'Active')); d.commit(); return redirect('/users/customers')
    rows=d.execute("SELECT * FROM customers WHERE owner_id=?", (o['id'],)).fetchall()
    tr="".join([f"<tr><td>{c['name']}</td><td>{c['phone']}</td><td>{c['package']}</td><td><span class='badge'>Active</span></td></tr>" for c in rows])
    body=f"<div class='card red-card'><h2>Add Customer</h2><form method='POST' style='display:flex;gap:10px;flex-wrap:wrap'><input name='name' placeholder='Name' style='flex:1' required><input name='phone' placeholder='Phone' style='flex:1'><input name='package' placeholder='Package' style='flex:1'><button>Add</button></form></div><br><div class='card'><table><thead><tr><th>Name</th><th>Phone</th><th>Package</th><th>Status</th></tr></thead><tbody>{tr}</tbody></table></div>"
    return page(o,'users','Customers',body)
@app.route('/users/roles')
def users_roles():
    o=current_owner()
    if not o: return redirect('/login')
    body="<div class='card'><table><thead><tr><th>Role</th><th>Permissions</th></tr></thead><tbody><tr><td><b>Owner</b></td><td>Full access - Sales, Vouchers, Users, Settings</td></tr><tr><td><b>Manager</b></td><td>Sales, Vouchers, Customers</td></tr><tr><td><b>Cashier</b></td><td>Sell vouchers only</td></tr><tr><td><b>Agent</b></td><td>View sales only</td></tr></tbody></table></div>"
    return page(o,'users','Roles & Permissions',body)

@app.route('/sales')
def sales():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]; cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 5", (o['id'],)).fetchall()
    bars="".join([f"<div class='bar' style='height:{h*3}px'></div>" for h in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    rows="".join([f"<tr><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b style='color:#e60000'>+UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>PAID</span></td></tr>" for v in vs])
    body=f"<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px'><div class='card red-card'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {int(tot):,}</h2><small>{cnt} Vouchers</small></div><div class='card red-card'><p style='color:#94a3b8'>Voucher Sales</p><h2>UGX {int(tot):,}</h2><small>Physical vouchers</small></div><div class='card red-card'><p style='color:#94a3b8'>Balance</p><h2>UGX {int(int(tot)*0.8):,}</h2><small>Available</small></div></div><br><div class='card'><h2>Sales Overview</h2><div style='display:flex;gap:8px;align-items:flex-end;height:150px;margin-top:15px'>{bars}</div></div><br><div class='card'><h2>Recent Voucher Sales</h2><table><thead><tr><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table></div>"
    return page(o,'sales','Sales Overview',body)
@app.route('/sales/vouchers')
def sales_vouchers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall(); tot=sum([v['price'] for v in vs])
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b>UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>PAID</span></td></tr>" for v in vs])
    body=f"<p style='color:#94a3b8'>Total: <b style='color:#e60000'>UGX {tot:,}</b> • {len(vs)} sales</p><div class='card'><input placeholder='Search...' style='margin-bottom:10px' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){{r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'}})\"><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p></div>"
    return page(o,'sales','Voucher Sales',body)
@app.route('/transactions')
def transactions():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall(); tot=sum([v['price'] for v in vs])
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td>{v['created_at']}</td><td style='color:#e60000'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><b style='color:#e60000'>+UGX {v['price']:,}</b></td><td>Mobile Money</td><td><span class='badge'>COMPLETED</span></td></tr>" for v in vs])
    body=f"<p style='color:#94a3b8'>Total: <b style='color:#e60000'>UGX {tot:,}</b> • {len(vs)} transactions</p><div class='card'><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Date</th><th>Code</th><th>Package</th><th>Amount</th><th>Payment</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p></div>"
    return page(o,'trans','Transactions',body)
@app.route('/sales/disbursements')
def sales_disbursements():
    o=current_owner()
    if not o: return redirect('/login')
    d=db(); tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]; bal=int(tot*0.8)
    body=f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:12px'><div class='card red-card'><p style='color:#94a3b8'>Available Balance</p><h2>UGX {bal:,}</h2><br><button>Withdraw Now</button></div><div class='card red-card'><p style='color:#94a3b8'>Total Disbursed</p><h2>UGX 0</h2><small>No payouts yet</small></div></div><br><div class='card'><h2>Payout History</h2><p style='color:#94a3b8'>No disbursements yet.</p></div>"
    return page(o,'sales','Disbursements',body)

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)))
