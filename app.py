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
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/dashboard','📊 Usage Analytics','analytics')}{a('/dashboard','🛟 Support Hub','support')}{a('/dashboard','💰 Sales ▾','sales')}{a('/dashboard','💳 Float ▾','float')}{a('/dashboard','👥 Users ▾','users')}{a('/packages','📦 Packages','packages')}{a('/dashboard','💸 Transactions','trans')}{a('/dashboard','🧾 Disbursements','disb')}{a('/dashboard','🏪 Agent PoS','pos')}{a('/vouchers','🎟️ Vouchers','vouchers')}{a('/dashboard','🌐 Remote Access','remote')}{a('/dashboard','⚙️ Settings ▾','settings')}</div>"

def topbar(o):
    return f"<div style='display:flex;justify-content:space-between;align-items:center;position:relative'><div><h1 style='margin:0'>{o['name']} WiFi</h1></div><div style='display:flex;gap:10px'><button onclick=\"tog('themeMenu');event.stopPropagation()\" style='background:#1e293b;color:white'>Theme</button><div onclick=\"tog('profileMenu');event.stopPropagation()\" style='width:40px;height:40px;border-radius:50%;background:#22c55e;color:white;display:flex;align-items:center;justify-content:center;font-weight:bold;cursor:pointer'>{o['name'][0].upper()}</div></div><div id='profileMenu' class='menu' style='position:absolute;right:0;top:60px;width:240px'><div><b>{o['name']}</b><br><small>{o['email']}</small></div><a href='/account' style='display:block;padding:10px;color:white;text-decoration:none'>Manage account</a><a href='/logout' style='display:block;padding:10px;color:white;text-decoration:none'>Sign out</a></div><div id='themeMenu' class='menu' style='position:absolute;right:0;top:50px'><div>Light</div><div>Dark</div><div>System</div></div></div>"

BASE_CSS = "<style>body{margin:0;font-family:Arial;background:#0f172a;color:white} .wrap{display:flex} .side{width:230px;background:#0f172a;border-right:1px solid #1e293b;padding:15px;min-height:100vh} .side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px 8px;border-radius:8px} .side a.on{background:#1e293b;color:white} .main{flex:1;padding:20px} table{width:100%;border-collapse:collapse} th,td{padding:14px;text-align:left;border-bottom:1px solid #1e293b;font-size:14px} th{color:#94a3b8;font-weight:normal} tr.sel{background:#1e293b!important} button{background:white;color:#111;border:0;padding:10px 16px;border-radius:8px;font-weight:bold} input{padding:10px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white;width:100%;margin:6px 0} .menu{display:none;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;z-index:99} .sw{position:relative;display:inline-block;width:44px;height:24px} .sw input{opacity:0;width:0;height:0} .sw span{position:absolute;inset:0;background:#334155;border-radius:20px} .sw span:before{content:'';position:absolute;width:18px;height:18px;background:#94a3b8;border-radius:50%;top:3px;left:3px} .sw input:checked+span{background:#e2e8f0} .sw input:checked+span:before{left:23px;background:#0f172a} .pgbtn{background:#1e293b!important;color:#94a3b8!important;border:1px solid #334155!important;padding:8px 14px!important} .card{background:#1e293b;border-radius:12px;padding:15px} @media(max-width:700px){.side{display:none}}</style>"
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

@app.route('/dashboard')
def dashboard():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    ps=d.execute("SELECT COUNT(*) FROM packages WHERE owner_id=?", (o['id'],)).fetchone()[0]
    vs=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'dash')}<div class='main'>{topbar(o)}<h1>Dashboard</h1><div style='display:grid;grid-template-columns:1fr 1fr;gap:12px'><div class='card'><p>Net Sales</p><h2>UGX 0</h2></div><div class='card'><p>Voucher Sales</p><h2>UGX 0</h2></div><div class='card'><p>Packages</p><h2>{ps}</h2></div><div class='card'><p>Vouchers</p><h2>{vs}</h2></div></div><br><a href='/packages'><button>Manage Packages</button></a> <a href='/vouchers'><button style='background:#334155;color:white'>Vouchers</button></a></div></div></body></html>"

@app.route('/router')
def router():
    o=current_owner()
    if not o: return redirect('/login')
    return f"<html><head>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'router')}<div class='main'>{topbar(o)}<h1>Router</h1><p>Connect your MikroTik router here.</p><a href='/dashboard'><button>Back</button></a></div></div></body></html>"

# ===== COMPLETE PACKAGES - WITH ALL CONTROLS =====
@app.route('/packages', methods=['GET','POST'])
def packages():
    o=current_owner()
    if not o: return redirect('/login')
    d=db()
    c=d.execute("SELECT COUNT(*) FROM packages WHERE owner_id=?", (o['id'],)).fetchone()[0]
    if c==0:
        for n,pr,du in [("3-HOURS",500,"3 H"),("12-HOURS",1000,"12 H"),("DAILY",1000,"24 H"),("WEEKLY",6000,"1 W")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],n,pr,du))
        d.commit()
    if request.method=='POST':
        d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],request.form['duration']))
        d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    rows=""
    for i,p in enumerate(ps):
        data="5 GB" if "12-HOURS" in p['name'] else "Unlimited"
        checked="" if i==1 else "checked"
        rows+=f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>{p['name']}</b></td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td>UGX 0</td><td>Unlimited</td><td>{data}</td><td><label class='sw'><input type='checkbox' {checked}><span></span></label></td><td><span style='cursor:pointer' onclick=\"document.getElementById('m{p['id']}').style.display=document.getElementById('m{p['id']}').style.display=='block'?'none':'block';event.stopPropagation()\">...</span><div id='m{p['id']}' class='menu' style='position:absolute'><a href='/package/delete/{p['id']}' style='display:block;color:#f87171;text-decoration:none;padding:8px'>Delete</a><div style='padding:8px'>Edit</div></div></td></tr>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'packages')}<div class='main'>{topbar(o)}<h1 style='margin-bottom:0'>Manage Packages</h1><p style='color:#94a3b8'>Create and manage your Hotspot packages and PPPoE subscription plans.</p><div style='display:flex;gap:10px;margin:15px 0;position:relative'><input placeholder='Filter packages...' style='flex:1' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){{r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'}})\"><button onclick=\"document.getElementById('addForm').style.display=document.getElementById('addForm').style.display=='block'?'none':'block'\">+ Create Package</button><button onclick=\"tog('colMenu');event.stopPropagation()\" style='background:#1e293b;color:white;border:1px solid #334155'>Columns ▾</button><div id='colMenu' class='menu' style='position:absolute;right:0;top:45px;width:200px'><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Package Name</label><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Price</label><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Duration</label><label style='display:block;padding:8px'><input type='checkbox' checked style='width:auto'> Status</label></div></div><div id='addForm' style='display:none;background:#1e293b;border-radius:12px;padding:15px;margin-bottom:12px'><h3>+ Create Package</h3><form method='POST'><input name='name' placeholder='Package Name e.g. MONTHLY' required><input name='price' placeholder='Price e.g. 20000' type='number' required><input name='duration' placeholder='Duration e.g. 30 D / 1 M' required><button>Create Package</button></form></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Package Name</th><th>Price</th><th>Duration</th><th>Agent Commission</th><th>Speed Limit</th><th>Data Limit</th><th>Status</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount' style='color:#94a3b8'>0 of {len(ps)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div></div></body></html>"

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
        code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', k=8))
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,status) VALUES(?,?,?,?,?)",(o['id'],code,request.form['package'],request.form['price'],'Unused')); d.commit(); return redirect('/vouchers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=?", (o['id'],)).fetchall()
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    opts="".join([f"<option>{p['name']} - {p['price']}</option>" for p in ps])
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>{v['code']}</b></td><td>{v['package']}</td><td>UGX {v['price']}</td><td>{v['status']}</td></tr>" for v in vs])
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'>{BASE_CSS}</head><body>{BASE_JS}<div class='wrap'>{sidebar(o,'vouchers')}<div class='main'>{topbar(o)}<h1>Manage Vouchers</h1><p style='color:#94a3b8'>Create and manage vouchers.</p><div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Filter vouchers...' style='flex:1' onkeyup=\"var q=this.value.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){{r.style.display=r.innerText.toLowerCase().includes(q)?'':'none'}})\"><button onclick=\"document.getElementById('addForm').style.display=document.getElementById('addForm').style.display=='block'?'none':'block'\">+ Create Voucher</button><button style='background:#1e293b;color:white;border:1px solid #334155'>Columns ▾</button></div><div id='addForm' style='display:none;background:#1e293b;border-radius:12px;padding:15px;margin-bottom:12px'><form method='POST'><select name='package' style='padding:10px;width:100%;background:#0f172a;color:white;border-radius:8px'>{opts}</select><input name='price' placeholder='Price' type='number' required><button>Create Voucher</button></form></div><table><thead><tr><th><input type='checkbox' style='width:auto' onclick='selectAll(this)'></th><th>Code</th><th>Package</th><th>Price</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p><div style='text-align:right'><button class='pgbtn'>Previous</button> <button class='pgbtn'>Next</button></div></div></div></body></html>"

if __name__=='__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
