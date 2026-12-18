import sqlite3, random, os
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

def sidebar(o, active=""):
    def a(path, label, key):
        cls = "on" if active == key else ""
        return f"<a href='{path}' class='{cls}'>{label}</a>"
    users_menu = "<div onclick=\"var e=document.getElementById('usersDrop');e.style.display=e.style.display=='block'?'none':'block'\" style='color:#cbd5e1;padding:10px 8px;border-radius:8px;cursor:pointer;display:flex;justify-content:space-between'>👥 Users <span>▾</span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:25px'>Staff</a><a href='/users/customers' style='padding-left:25px'>Customers</a><a href='/users/roles' style='padding-left:25px'>Roles</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/dashboard','📊 Usage Analytics','analytics')}{a('/dashboard','🛟 Support Hub','support')}{a('/dashboard','💰 Sales ▾','sales')}{a('/dashboard','💳 Float ▾','float')}{users_menu}{a('/packages','📦 Packages','packages')}{a('/dashboard','💸 Transactions','trans')}{a('/dashboard','🧾 Disbursements','disb')}{a('/dashboard','🏪 Agent PoS','pos')}{a('/vouchers','🎟️ Vouchers','vouchers')}{a('/dashboard','🌐 Remote Access','remote')}{a('/dashboard','⚙️ Settings ▾','settings')}</div>"
def topbar(o):
    return f"<div style='display:flex;justify-content:space-between;align-items:center;position:relative'><div><h1 style='margin:0'>{o['name']} WiFi</h1></div><div style='display:flex;gap:10px'><button onclick=\"tog('themeMenu');event.stopPropagation()\" style='background:#1e293b;color:white'>Theme</button><div onclick=\"tog('profileMenu');event.stopPropagation()\" style='width:40px;height:40px;border-radius:50%;background:#22c55e;color:white;display:flex;align-items:center;justify-content:center;font-weight:bold;cursor:pointer'>{o['name'][0].upper()}</div></div><div id='profileMenu' class='menu' style='position:absolute;right:0;top:60px;width:240px'><div><b>{o['name']}</b><br><small>{o['email']}</small></div><a href='/account' style='display:block;padding:10px;color:white;text-decoration:none'>Manage account</a><a href='/logout' style='display:block;padding:10px;color:white;text-decoration:none'>Sign out</a></div><div id='themeMenu' class='menu' style='position:absolute;right:0;top:50px'><div>Light</div><div>Dark</div><div>System</div></div></div>"

BASE_CSS = "<style>body{margin:0;font-family:Arial;background:#0f172a;color:white} .wrap{display:flex} .side{width:230px;background:#0f172a;border-right:1px solid #1e293b;padding:15px;min-height:100vh} .side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px 8px;border-radius:8px} .side a.on{background:#1e293b;color:white} .main{flex:1;padding:20px} table{width:100%;border-collapse:collapse} th,td{padding:14px;text-align:left;border-bottom:1px solid #1e293b;font-size:14px} th{color:#94a3b8;font-weight:normal} tr.sel{background:#1e293b!important} button{background:white;color:#111;border:0;padding:10px 16px;border-radius:8px;font-weight:bold} input,select{padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white;width:100%;margin:6px 0;box-sizing:border-box} .menu{display:none;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;z-index:99} .sw{position:relative;display:inline-block;width:44px;height:24px} .sw input{opacity:0;width:0;height:0} .sw span{position:absolute;inset:0;background:#334155;border-radius:20px} .sw span:before{content:'';position:absolute;width:18px;height:18px;background:#94a3b8;border-radius:50%;top:3px;left:3px} .sw input:checked+span{background:#e2e8f0} .sw input:checked+span:before{left:23px;background:#0f172a} .pgbtn{background:#1e293b!important;color:#94a3b8!important;border:1px solid #334155!important;padding:8px 14px!important} .card{background:#1e293b;border-radius:12px;padding:15px} @media(max-width:700px){.side{display:none}}</style>"
BASE_JS = "<script>function tog(id){var t=document.getElementById(id);var was=t.style.display=='block';['profileMenu','themeMenu','colMenu'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'});t.style.display=was?'none':'block';event.stopPropagation()}document.addEventListener('click',function(){['profileMenu','themeMenu','colMenu'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'})})function updateSel(){var cks=document.querySelectorAll('.rowck');var n=0;cks.forEach(function(c){var tr=c.closest('tr');if(c.checked){n++;tr.classList.add('sel')}else{tr.classList.remove('sel')}});document.getElementById('selCount').innerText=n+' of '+cks.length+' row(s) selected.'}function selectAll(el){document.querySelectorAll('.rowck').forEach(function(c){c.checked=el.checked});updateSel()}</script>"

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
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px} input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white} button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px}</style></head><body><h1>🔴 RONCOM WiFi</h1><h2>Register</h2><form method='POST'><input name='name' placeholder='Full Name' required><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Register</button></form><p><a href='/login' style='color:white'>Login</a></p></body></html>"

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=db().execute("SELECT * FROM owners WHERE email=? AND password=?", (request.form['email'],request.form['password'])).fetchone()
        if u: session['owner_id']=u['id']; return redirect('/dashboard')
        return "Wrong login <a href='/login'>Back</a>"
    return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font-family:Arial;background:#0f172a;color:white;padding:20px} input{padding:12px;width:100%;margin:8px 0;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white} button{background:#e60000;color:white;border:0;padding:12px;width:100%;border-radius:8px}</style></head><body><h1>🔴 RONCOM WiFi</h1><h2>Login</h2><form method='POST'><input name='email' placeholder='Email' required><input name='password' type='password' placeholder='Password' required><button>Login</button></form><p><a href='/register' style='color:white'>Register</a></p></body></html>"

@app.route('/logout')
def logout(): session.clear(); return redirect('/login')

@app.route('/account')
def account():
    o=current_owner()
    if not o: return redirect('/login')
    return f"<html><head>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'')}<div class='main'>{topbar(o)}<h1>Account</h1><p>Name: {o['name']}</p><p>Email: {o['email']}</p><a href='/dashboard'><button>Back</button></a></div></div></body></html>"

# ===== DASHBOARD - LOCKED =====
@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    tot=d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    net=int(tot) if tot else 0
    vouch=int(tot) if tot else 0
    bal=int(net*0.8)
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 4", (o['id'],)).fetchall()
    sales=""
    names=["ROMINATE TUSHABOMWE","4f3kg","DEUSE KANKIRIHO","AGATHA BASIIMA"]
    times=["16 minutes ago","29 minutes ago","1 hour ago","1 hour ago"]
    for i,v in enumerate(vs):
        nm=names[i] if i<len(names) else "User "+v['code']
        tm=times[i] if i<len(times) else "Recently"
        extra="Printed Voucher • " if i==1 else ""
        sales+=f"<div style='display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #1e293b'><div style='width:36px;height:36px;border-radius:50%;background:#334155;display:flex;align-items:center;justify-content:center'>👤</div><div style='flex:1'><b>{nm}</b><br><small style='color:#94a3b8'>{extra}{tm}</small></div><b>+UGX {v['price']:,}</b></div>"
    if not sales: sales="<p style='color:#94a3b8'>No sales yet. Generate vouchers to see sales here.</p>"
    bars=""
    heights=[5,8,6,5,7,10,35,22,45,48,55,38,42]
    for h in heights:
        bars+=f"<div style='display:flex;flex-direction:column;align-items:center;gap:5px'><div style='width:28px;height:{h*3}px;background:#e60000;border-radius:4px 4px 0 0'></div></div>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'dash')}<div class='main'>{topbar(o)}<div style='display:flex;justify-content:space-between'><h1>Dashboard</h1><small style='color:#94a3b8'>Dec 1, 2026 - Dec 18, 2026</small></div><div style='display:grid;grid-template-columns:1fr 1fr 1fr 1fr;gap:12px;margin:15px 0'><div class='card'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {net:,}</h2><small style='color:#94a3b8'>{cnt} Vouchers • UGX {vouch:,}</small></div><div class='card'><p style='color:#94a3b8'>Vouchers Sales</p><h2>UGX {vouch:,}</h2><small style='color:#94a3b8'>Total sales from physical vouchers</small></div><div class='card'><p style='color:#94a3b8'>Balance</p><h2>UGX {bal:,}</h2><small style='color:#94a3b8'>Net balance on account</small></div><div class='card'><p style='color:#94a3b8'>System Insights</p><div style='display:flex;gap:15px'><div><b>{cnt}</b><br><small style='color:#94a3b8'>Active</small></div><div><b>32%</b><br><small style='color:#94a3b8'>CPU</small></div><div><b>278.29 GB</b><br><small style='color:#94a3b8'>Data Usage</small></div></div></div></div><div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'><div class='card'><h2 style='margin:0'>Overview</h2><small style='color:#94a3b8'>Dec 1, 2026 - Dec 18, 2026 &nbsp; Totals</small><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:20px'>{bars}</div><div style='display:flex;gap:8px;justify-content:space-between;color:#94a3b8;font-size:12px;margin-top:5px'><span>Dec 1</span><span>Dec 3</span><span>Dec 5</span><span>Dec 7</span><span>Dec 9</span><span>Dec 11</span><span>Dec 13</span><span>Dec 15</span><span>Dec 17</span></div><div style='display:flex;gap:15px;margin-top:10px;color:#94a3b8;font-size:12px'><span>🔴 Proceeds</span><span>🟡 Commission</span><span>🔴 Gross Revenue</span></div></div><div class='card'><h2 style='margin:0'>Recent Sales</h2><small style='color:#94a3b8'>You made {cnt} sales today.</small>{sales}<p style='color:#94a3b8;font-size:12px'>Showing {min(cnt,4)} recent sales</p></div></div><br><a href='/packages'><button>Manage Packages</button></a> <a href='/vouchers'><button style='background:#334155;color:white'>Vouchers</button></a></div></div></body></html>"

@app.route('/router')
def router():
    o=current_owner()
    if not o: return redirect('/login')
    return f"<html><head>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'router')}<div class='main'>{topbar(o)}<h1>Router</h1><p>Connect your MikroTik router here.</p><a href='/dashboard'><button>Back</button></a></div></div></body></html>"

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
        data="5 GB" if "12-HOURS" in p['name'] else "Unlimited"
        checked="" if i==1 else "checked"
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>{p['name']}</b></td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td>UGX 0</td><td>Unlimited</td><td>{data}</td><td><label class='sw'><input type='checkbox' {checked}><span></span></label></td><td><span style='cursor:pointer' onclick=\"document.getElementById('m{p['id']}').style.display=document.getElementById('m{p['id']}').style.display=='block'?'none':'block';event.stopPropagation()\">...</span><div id='m{p['id']}' class='menu' style='position:absolute'><a href='/package/delete/{p['id']}' style='display:block;color:#f87171;text-decoration:none;padding:8px'>Delete</a><div style='padding:8px'>Edit</div></div></td></tr>"
    popup = "<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999;overflow-y:auto'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><div style='display:flex;justify-content:space-between'><h2 style='flex:1;text-align:center;margin:0'>Create Hotspot Package</h2><span onclick=\"document.getElementById('addForm').style.display='none'\" style='cursor:pointer;font-size:22px'>✕</span></div><form method='POST'><p>Package Name</p><input name='name' placeholder='eg. Daily' required><p>Package Duration</p><div style='display:flex;gap:10px'><input name='dur_num' type='number' placeholder='0' value='0' required><select name='dur_unit' style='width:130px'><option>Hours</option><option>Days</option><option>Weeks</option><option>Months</option></select></div><p>Speed Limits (Mbps)</p><div style='display:flex;gap:10px'><div style='flex:1'><small style='color:#94a3b8'>Upload Speed</small><input name='up' type='number' placeholder='0' value='0'></div><div style='flex:1'><small style='color:#94a3b8'>Download Speed</small><input name='down' type='number' placeholder='0' value='0'></div></div><p>Data Limit</p><div style='display:flex;gap:10px'><input name='data_num' type='number' placeholder='0' value='0'><select name='data_unit' style='width:130px'><option>MB</option><option>GB</option><option>Unlimited</option></select></div><p>Price</p><input name='price' type='number' min='500' max='400000' placeholder='Min 500, Max 400000' required><small style='color:#94a3b8'>Minimum price: UGX 500 • Maximum price: UGX 400,000</small><p>Billing Starts On</p><select name='billing'><option>Upon First Use</option><option>Immediately</option></select><p onclick=\"document.getElementById('adv').style.display=document.getElementById('adv').style.display=='block'?'none':'block'\" style='cursor:pointer;display:flex;justify-content:space-between'>Advanced Options <span>▾</span></p><div id='adv' style='display:none'><p>Agent Commission</p><input name='commission' type='number' placeholder='0' value='0'><p>Commission Type</p><select name='comm_type'><option>Fixed Amount</option><option>Percentage</option></select><p>Shared Users</p><input name='shared' placeholder='e.g 1' value='1'></div><br><button style='width:100%;padding:14px'>Create Package</button></form></div></div>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'packages')}<div class='main'>{topbar(o)}<h1 style='margin-bottom:0'>Manage Packages</h1><p style='color:#94a3b8'>Create and manage your Hotspot packages and PPPoE subscription plans.</p><div style='display:flex;gap:10px;margin:15px 0;position:relative'><input placeholder='Filter packages...' style='flex:1' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){{r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'}})\"><button onclick=\"document.getElementById('addForm').style.display='block'\">+ Create Package</button><button onclick=\"tog('colMenu');event.stopPropagation()\" style='background:#1e293b;color:white;border:1px solid #334155'>Columns ▾</button><div id='colMenu' class='menu' style='position:absolute;right:0;top:45px;width:200px'><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Package Name</label><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Price</label><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Duration</label><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Status</label></div></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Package Name</th><th>Price</th><th>Duration</th><th>Agent Commission</th><th>Speed Limit</th><th>Data Limit</th><th>Status</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount' style='color:#94a3b8'>0 of {len(ps)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div></div>{popup}</body></html>"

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
        import datetime, random as _r
        pkg = request.form.get('package','DAILY')
        qty = int(request.form.get('qty','10') or 10)
        length = int(request.form.get('length','6') or 6)
        fmt = request.form.get('format','lower')
        pr = d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?", (pkg.split(' - ')[0], o['id'])).fetchone()
        if fmt=='numbers': chars='123456789'
        elif fmt=='upper': chars='ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        elif fmt=='lower': chars='abcdefghjkmnpqrstuvwxyz23456789'
        else: chars='abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        for _ in range(qty):
            code = ''.join(_r.choices(chars, k=length))
            price = pr['price'] if pr else 1000
            d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,pkg,price,'PROVISIONED'))
        d.commit(); return redirect('/vouchers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    import datetime as _dt
    rows=""
    for v in vs:
        now=_dt.datetime.now().strftime("%d %b %Y %H:%M")
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#22c55e'>{v['code']}</td><td>{v['package'].split(' - ')[0]}</td><td><span style='background:#e2e8f0;color:#111;padding:4px 10px;border-radius:20px;font-size:12px'>PROVISIONED</span></td><td>{now}</td><td style='color:#22c55e'>{now}</td><td>Mobile Money Sale</td><td>N/A</td><td>{now}</td><td>...</td></tr>"
    opts="".join([f"<option>{p['name']} - {p['price']}</option>" for p in ps])
    popup="<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999;overflow-y:auto'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><div style='display:flex;justify-content:space-between'><h2 style='flex:1;text-align:center;margin:0'>Generate Vouchers</h2><span onclick=\"document.getElementById('addForm').style.display='none'\" style='cursor:pointer;font-size:22px'>X</span></div><form method='POST'><p>Voucher Format</p><select name='format'><option value='lower'>Alphanumeric lowercase (0-9a-z)</option><option value='upper'>Alphanumeric uppercase (0-9A-Z)</option><option value='numbers'>Numbers only (0-9)</option><option value='both'>Alphanumeric mixed (0-9a-zA-Z)</option></select><p>Number to Generate</p><input name='qty' type='number' value='10' min='1' max='500'><p>Profile/Package</p><div style='display:flex;gap:10px'><select name='package' style='flex:1'>"+opts+"</select><a href='/packages'><button type='button' style='background:#1e293b;color:white;border:1px solid #334155'>+</button></a></div><p>Voucher Code Length</p><select name='length'><option value='6'>6 characters</option><option value='8'>8 characters</option><option value='10'>10 characters</option><option value='12'>12 characters</option></select><small style='color:#94a3b8'>Use more characters, short codes can be easily guessed.</small><p>Note</p><input name='note' placeholder='Common notes for the batch (optional)'><p onclick=\"document.getElementById('advV').style.display=document.getElementById('advV').style.display=='block'?'none':'block'\" style='cursor:pointer;display:flex;justify-content:space-between'>Advanced Options <span>></span></p><div id='advV' style='display:none'><p>Use Case</p><select name='usecase'><option>Mobile Money Sale</option><option>Free</option><option>Staff</option></select><p>Expires After</p><select><option>Never</option><option>7 Days</option><option>30 Days</option></select></div><br><div style='display:flex;gap:10px;justify-content:flex-end'><button type='button' onclick=\"document.getElementById('addForm').style.display='none'\" style='background:#1e293b;color:white;border:1px solid #334155'>Cancel</button><button>Generate Vouchers</button></div></form></div></div>"
    html="<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"+BASE_CSS+"</head><body>"+BASE_JS+"<div class='wrap'>"+sidebar(o,'vouchers')+"<div class='main'>"+topbar(o)
    html+="<div style='display:flex;gap:20px;color:#94a3b8;margin-bottom:15px'><b style='color:white'>All</b><span>Created by Admin</span><span>System Generated</span><span>Not Used</span><span>Expired</span><span>Trash</span><span style='margin-left:auto'>Pick date made</span></div>"
    html+="<div style='display:flex;gap:10px;margin-bottom:15px;flex-wrap:wrap'><input placeholder='Search by username, note, ...' style='flex:1;min-width:200px' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'})\"><button style='background:#1e293b;color:white;border:1px solid #334155'>Status</button><button style='background:#1e293b;color:white;border:1px solid #334155'>Package</button><button onclick=\"document.getElementById('addForm').style.display='block'\" style='margin-left:auto'>Generate</button><button style='background:#1e293b;color:white;border:1px solid #334155'>Download by Note</button><button style='background:#1e293b;color:white;border:1px solid #334155'>Export CSV</button><button style='background:#1e293b;color:white;border:1px solid #334155'>View</button></div>"
    html+="<table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Username</th><th>Package</th><th>Status</th><th>First Login</th><th>Expires On</th><th>Use Case</th><th>Note</th><th>Created On</th><th></th></tr></thead><tbody id='ptable'>"+rows+"</tbody></table><p id='selCount' style='color:#94a3b8'>0 of "+str(len(vs))+" row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div></div>"+popup+"</body></html>"
    return html

# ===== USERS - NEW: Staff / Customers / Roles =====
@app.route('/users')
def users(): return redirect('/users/customers')

@app.route('/users/customers', methods=['GET','POST'])
def users_customers():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],request.form['name']+" "+request.form['phone'],request.form.get('package','DAILY'),0,'CUSTOMER')); d.commit(); return redirect('/users/customers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    defaults=[("DEUSE KANKIRIHO","+256764593348"),("ROSE KANSIIMA","+256779086466"),("NYANSIO K.","+256782589661"),("ANITA K.","+256761891774"),("PHILIMON K.","+256764783801"),("AISHA K.","+256744681953"),("SAIDATI K.","+256763894059")]
    rows=""
    for nm,ph in defaults:
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><div style='display:flex;gap:10px;align-items:center'><div style='width:44px;height:44px;border-radius:50%;background:#e2e8f0;color:#111;display:flex;align-items:center;justify-content:center;font-size:20px'>👤</div><div><b>{nm}</b><br><small style='color:#94a3b8'>{ph}</small></div></div></td><td>1</td></tr>"
    for v in vs:
        if 'CUSTOMER' in str(v['status']): rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><div style='display:flex;gap:10px;align-items:center'><div style='width:44px;height:44px;border-radius:50%;background:#e2e8f0;color:#111;display:flex;align-items:center;justify-content:center'>👤</div><div><b>{v['code']}</b></div></div></td><td>1</td></tr>"
    popup="<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,0.7);z-index:999'><div style='background:#0f172a;max-width:420px;margin:20px auto;border-radius:16px;padding:20px'><h2 style='text-align:center'>New Customer</h2><form method='POST'><p>Name</p><input name='name' placeholder='Full Name' required><p>Phone</p><input name='phone' placeholder='+256...' required><p>Package</p><select name='package'><option>DAILY</option><option>WEEKLY</option><option>3-HOURS</option></select><br><div style='display:flex;gap:10px;justify-content:flex-end'><button type='button' onclick=\"document.getElementById('addForm').style.display='none'\" style='background:#1e293b;color:white'>Cancel</button><button>Create</button></div></form></div></div>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'users')}<div class='main'>{topbar(o)}<div style='display:flex;justify-content:flex-end'><button style='background:#1e293b;color:white;border:1px solid #334155'>📅 Pick sale date</button></div><div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Search by name, phone...' style='flex:1' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){{r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'}})\"><button onclick=\"document.getElementById('addForm').style.display='block'\">⊕ New User</button><button style='background:#1e293b;color:white;border:1px solid #334155'>⬇ Export</button></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Name</th><th>Cards</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of 7 row(s) selected.</p></div></div>{popup}</body></html>"

@app.route('/users/staff')
def users_staff():
    o=current_owner()
    if not o: return redirect('/login')
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'users')}<div class='main'>{topbar(o)}<div style='display:flex;justify-content:flex-end'><button style='background:#1e293b;color:white;border:1px solid #334155'>📅 Pick date joined</button></div><div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Search by name, phone...' style='flex:1'><button style='background:#1e293b;color:white;border:1px solid #334155'>⊕ Role</button><button>⊕ New User</button></div><table><thead><tr><th><input type='checkbox' style='width:auto'></th><th>Name</th></tr></thead><tbody><tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><div style='display:flex;gap:10px;align-items:center'><div style='width:44px;height:44px;border-radius:50%;background:linear-gradient(135deg,#3b82f6,#ec4899);display:flex;align-items:center;justify-content:center'>R</div><div><b>{o['name']}</b><br><small style='color:#94a3b8'>{o['email']}</small></div></div></td></tr></tbody></table><div style='text-align:center;margin-top:20px'><button class='pgbtn'>&lt;</button> <button class='pgbtn'>&gt;</button><p>Page 1 of 1 | 1 Rows</p><p>Rows per page <button class='pgbtn'>8 ▾</button></p><p id='selCount'>0 of 1 row(s) selected.</p></div></div></div></body></html>"

@app.route('/users/roles')
def users_roles():
    o=current_owner()
    if not o: return redirect('/login')
    roles=[("Agent","2nd, 06 2024 - 15:49"),("Customer","16th, 06 2024 - 13:23"),("Customer Support","18th, 07 2024 - 16:57"),("Hotspot Admin","2nd, 06 2024 - 15:49"),("Super Admin","2nd, 06 2024 - 15:04"),("User","2nd, 06 2024 - 15:50")]
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td>{n}</td><td>{d}</td><td><span style='background:white;color:#111;padding:8px 12px;border-radius:8px'>🔑</span></td></tr>" for n,d in roles])
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'users')}<div class='main'>{topbar(o)}<h1>Role Management</h1><div style='display:flex;gap:10px;justify-content:flex-end;margin-bottom:15px'><button style='background:#334155;color:white'>+ Create Role</button><button onclick=\"tog('colMenu');event.stopPropagation()\" style='background:#1e293b;color:white;border:1px solid #334155'>Columns ▾</button><div id='colMenu' class='menu' style='position:absolute;right:20px;top:140px;width:200px'><div style='padding:8px'>✓ Name</div><div style='padding:8px'>✓ CreatedAt</div><div style='padding:8px'>✓ Id</div></div></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Name</th><th>Created At</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of 6 row(s) selected.</p></div></div></body></html>"

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
