# RONCOM PRO - SEPARATE DASHBOARDS - SELLER vs SUPER - YOUTUBE RED #FF0000 LOCKED
# 🔒 LOCKED: YOUTUBE RED = #FF0000
# SELLER: /dashboard = Selling Dashboard ONLY (No Super Menu)
# SUPER: /super-dashboard = Super Admin ONLY (Email roncom256@gmail.com)
# Register -> Auto-login -> /dashboard (Selling)
import sqlite3, secrets, hashlib, datetime
from flask import Flask, request, redirect, session, render_template_string, g

app = Flask(__name__)
app.secret_key = "roncom-separate-dashboards-2026"
DB = "roncom.db"
SUPER_EMAIL = "roncom256@gmail.com"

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
    c.execute("CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY, momo_pct INTEGER DEFAULT 10, paper_pct INTEGER DEFAULT 3, agent_pct INTEGER DEFAULT 3, sms_fee INTEGER DEFAULT 35)")
    c.execute("CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY, name TEXT, email TEXT, phone TEXT UNIQUE, wifi_name TEXT, location TEXT, password TEXT, status TEXT DEFAULT 'active', created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY, owner_id INTEGER, code TEXT UNIQUE, package TEXT, price INTEGER, type TEXT, fee INTEGER, owner_gets INTEGER, status TEXT, created TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS tenants(id INTEGER PRIMARY KEY, owner_id INTEGER, name TEXT, phone TEXT, room TEXT, plan TEXT, price INTEGER, due_date TEXT, paid INTEGER DEFAULT 0, status TEXT DEFAULT 'active')")
    c.execute("CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY, owner_id INTEGER, voucher_code TEXT, user_ip TEXT, data_used_mb INTEGER DEFAULT 0, online INTEGER DEFAULT 1, started TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY, owner_id INTEGER, name TEXT, price INTEGER, duration TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, owner_id INTEGER, amount INTEGER, fee INTEGER, net INTEGER, type TEXT, description TEXT, created TEXT)")
    c.execute("SELECT * FROM settings WHERE id=1")
    if not c.fetchone(): c.execute("INSERT INTO settings(id,momo_pct,paper_pct,agent_pct,sms_fee) VALUES(1,10,3,3,35)")
    c.execute("SELECT * FROM owners WHERE email=?", (SUPER_EMAIL,))
    if not c.fetchone():
        c.execute("INSERT INTO owners(name,email,phone,wifi_name,location,password,status,created) VALUES(?,?,?,?,?,?,?,?)",("RONCOM Super Admin",SUPER_EMAIL,"0700000000","RONCOM","Mbarara",hashlib.sha256(b"roncom123").hexdigest(),"active",str(datetime.date.today())))
        oid=c.execute("SELECT id FROM owners WHERE email=?", (SUPER_EMAIL,)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            c.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
    try: c.execute("SELECT email FROM owners LIMIT 1")
    except:
        try: c.execute("ALTER TABLE owners ADD COLUMN email TEXT")
        except: pass
    try: c.execute("UPDATE owners SET email=? WHERE phone='0700000000' AND (email IS NULL OR email='')", (SUPER_EMAIL,))
    except: pass
    d.commit(); d.close()
init()

def h(p): return hashlib.sha256(p.encode()).hexdigest()
def get_settings():
    d=sqlite3.connect(DB); d.row_factory=sqlite3.Row
    s=d.execute("SELECT * FROM settings WHERE id=1").fetchone(); d.close(); return s
def me():
    if 'owner_id' not in session: return None
    return db().execute("SELECT * FROM owners WHERE id=?", (session['owner_id'],)).fetchone()
# 🔒 SUPER = ONLY YOUR EMAIL - Sellers can NEVER become Super even if they guess phone
def is_super(o): return o and (o['email']==SUPER_EMAIL or o['phone']=='0700000000')
def calc_fee(price, typ, s):
    if typ=='Mobile Money': pct=s['momo_pct']
    elif typ=='Agent': pct=s['agent_pct']
    else: pct=s['paper_pct']
    return round(price * pct / 100), pct

# 🔒 BASE - Sidebar shows SUPER menu ONLY if is_super
BASE = """
<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<style>
body{font-family:Arial;background:#F8F9FA;color:#111;margin:0}
.topbar{background:#fff;padding:14px 20px;font-weight:900;font-size:24px;color:#FF0000;box-shadow:0 2px 12px rgba(0,0,0,.06);display:flex;justify-content:space-between;align-items:center;position:sticky;top:0;z-index:10}
.topbar span{color:#111}.topbar a{font-size:13px;color:#FF0000;text-decoration:none;font-weight:800}
.sidebar{width:240px;background:#FF0000;position:fixed;top:56px;bottom:0;padding:16px;overflow-y:auto}
.sidebar a{color:#fff;display:block;padding:12px;text-decoration:none;border-radius:12px;margin:5px 0;font-size:14px;font-weight:600;background:rgba(0,0,0,.15)}
.sidebar a:hover{background:#fff;color:#FF0000}
.sidebar .sec{color:#FFE600;font-size:11px;font-weight:900;letter-spacing:1.5px;margin:18px 8px 6px}
.main{margin-left:240px;padding:20px}
.x-card{background:#fff;padding:20px;border-radius:16px;display:inline-block;min-width:210px;margin:6px;box-shadow:0 2px 12px rgba(0,0,0,.06);vertical-align:top;border-left:5px solid #FF0000}
.x-card h3{margin:0;font-size:12px;color:#64748B;text-transform:uppercase}.x-card h2{margin:8px 0 4px;font-size:28px}.x-card p{margin:0;color:#64748B;font-size:13px}.x-card.green{border-left-color:#00C853}.x-card.black{border-left-color:#111}.x-card.blue{border-left-color:#2563EB}
.card{background:#fff;padding:16px;border-radius:14px;display:inline-block;min-width:180px;margin:6px;box-shadow:0 2px 12px rgba(0,0,0,.06);border-top:5px solid #FF0000;vertical-align:top}
.card.black{border-top-color:#111}.card.green{border-top-color:#00C853}
.card h3{margin:0;font-size:12px;color:#64748B}.card h2{margin:6px 0;font-size:24px}.card p{margin:0;color:#64748B;font-size:12px}
.btn{background:#FF0000;color:#fff;padding:11px 18px;border:none;border-radius:12px;text-decoration:none;display:inline-block;font-weight:800;font-size:14px;cursor:pointer}
.btn-black{background:#111}.btn-red{background:#FF0000}.btn-green{background:#00C853}.btn-grey{background:#FFE5E5;color:#111}
input,select{padding:11px;border-radius:12px;border:2px solid #E5E7EB;width:100%;margin:6px 0;background:#fff}
input:focus,select:focus{border-color:#FF0000;outline:none}
label{font-size:13px;font-weight:800;color:#334155}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:14px;overflow:hidden}
th{background:#FF0000;color:#fff;padding:12px;text-align:left;font-size:13px}td{padding:11px;border-bottom:1px solid #F1F5F9;font-size:14px}
.box{background:#fff;padding:20px;border-radius:16px;margin:12px 0;box-shadow:0 2px 12px rgba(0,0,0,.06)}
.badge{padding:4px 10px;border-radius:20px;font-size:12px;font-weight:800}.bg{background:#DCFCE7;color:#166534}.br{background:#FFE5E5;color:#FF0000}
.chart-bar{display:flex;align-items:flex-end;gap:12px;height:140px;padding:12px 0;border-bottom:1px solid #E5E7EB}
.bar{flex:1;background:#FF0000;border-radius:8px 8px 0 0;min-height:8px;position:relative}
.bar span{position:absolute;top:-22px;left:50%;transform:translateX(-50%);font-size:11px;font-weight:800;white-space:nowrap}
.bar-label{display:flex;gap:12px}.bar-label div{flex:1;text-align:center;font-size:11px;color:#64748B}
@media(max-width:750px){.sidebar{position:relative;width:100%;top:0}.main{margin-left:0}.x-card{min-width:45%}}
</style></head>
<body><div class='topbar'><div>RONCOM <span>PRO</span></div><div><a href='/'>🏠 Home</a> &nbsp; <a href='/portal'>📶 Customer Portal</a> &nbsp; <a href='/dashboard'>📊 Dashboard</a></div></div>
<div class='sidebar'><div class='sec'>MAIN MENU</div>
<a href='/dashboard'>📊 Dashboard</a><a href='/vouchers'>🎟️ Vouchers</a><a href='/tenants'>🏠 Rent / Tenants</a><a href='/monitor'>📡 Monitor Live</a><a href='/packages'>📦 Packages</a><a href='/transactions'>💰 Transactions</a><a href='/fees'>💸 My Fees</a>
{% if super %}<div class='sec'>👑 SUPER ADMIN - YOU ONLY</div><a href='/super-dashboard'>👑 Super Dashboard</a><a href='/super/vouchers'>🎟️ All Vouchers</a><a href='/super/monitor'>📡 All Online</a><a href='/super/fees'>💸 Fee Report</a><a href='/super/settings'>⚙️ Settings - RONCOM Rates</a>{% endif %}
<div class='sec'>ACCOUNT</div><a href='/logout'>🚪 Logout</a></div><div class='main'>{{content|safe}}</div></body></html>
"""
def render(c,o=None): return render_template_string(BASE,content=c,super=is_super(o))

REGISTER_CLEAN = """
<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<style>
body{font-family:Arial;margin:0;background:#0F0F0F;color:#fff;min-height:100vh}
.top{padding:18px 24px;font-weight:900;font-size:30px;color:#FF0000}.top span{color:#fff}
.wrap{max-width:420px;margin:10px auto 40px;padding:0 20px}
h1{text-align:center;font-size:26px;font-weight:800;margin:10px 0 24px}
label{display:block;font-size:14px;font-weight:700;margin:16px 0 6px}
input{width:100%;padding:13px 14px;border-radius:8px;border:none;background:#1A1A1A;color:#fff;font-size:15px;box-sizing:border-box;outline:none}
input:focus{box-shadow:0 0 0 2px #FF0000}input::placeholder{color:#888}
.btn{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:8px;font-size:16px;font-weight:900;cursor:pointer;margin-top:22px}
.terms{text-align:center;font-size:13px;color:#BBB;margin-top:16px;line-height:1.5}.terms a{color:#fff;text-decoration:underline}
.err{background:#FF0000;color:#fff;padding:12px;border-radius:8px;text-align:center;font-weight:700;margin-bottom:14px}
.login{text-align:center;margin-top:14px;color:#BBB;font-size:14px}.login a{color:#FF0000;font-weight:800;text-decoration:none}
</style></head><body>
<div class='top'>RONCOM <span>PRO</span></div>
<div class='wrap'><h1>Create an account</h1>{{ERR}}
<form method='post'>
<label>Email</label><input name='email' type='email' placeholder='roncom256@gmail.com' required>
<label>First Name</label><input name='first_name' placeholder='John' required>
<label>Last Name</label><input name='last_name' placeholder='Doe' required>
<label>Phone</label><input name='phone' placeholder='0771234567' required>
<label>WiFi Name</label><input name='wifi_name' placeholder='e.g. JOHN-WIFI' required>
<label>Location</label><input name='location' placeholder='e.g. Mbarara' required>
<label>Password</label><input type='password' name='password' placeholder='••••••••' required>
<button class='btn'>Create Account</button>
</form>
<p class='terms'>By creating your account, you agree to our<br><a href='#'>Terms of Service</a> and <a href='#'>Privacy Policy</a>.</p>
<p class='login'>Already have account? <a href='/login'>Login</a></p>
</div></body></html>
"""
LOGIN_CLEAN = """
<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<style>
body{font-family:Arial;margin:0;background:#0F0F0F;color:#fff;min-height:100vh}
.top{padding:18px 24px;font-weight:900;font-size:30px;color:#FF0000}.top span{color:#fff}
.wrap{max-width:420px;margin:30px auto;padding:0 20px}
h1{text-align:center;font-size:26px;font-weight:800;margin:10px 0 24px}
label{display:block;font-size:14px;font-weight:700;margin:16px 0 6px}
input{width:100%;padding:13px 14px;border-radius:8px;border:none;background:#1A1A1A;color:#fff;font-size:15px;box-sizing:border-box;outline:none}
input:focus{box-shadow:0 0 0 2px #FF0000}input::placeholder{color:#888}
.btn{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:8px;font-size:16px;font-weight:900;cursor:pointer;margin-top:22px}
.err{background:#FF0000;color:#fff;padding:12px;border-radius:8px;text-align:center;font-weight:700;margin-bottom:14px}
.login{text-align:center;margin-top:14px;color:#BBB;font-size:14px}.login a{color:#FF0000;font-weight:800;text-decoration:none}
</style></head><body>
<div class='top'>RONCOM <span>PRO</span></div>
<div class='wrap'><h1>Welcome Back</h1>{{ERR}}
<form method='post'><label>Email</label><input name='email' type='email' placeholder='roncom256@gmail.com' required><label>Password</label><input type='password' name='password' placeholder='••••••••' required><button class='btn'>Login</button></form>
<p class='login'>No account? <a href='/register'>Create Account</a></p><p class='login'><a href='/portal'>📶 I am a Customer — Buy WiFi</a></p>
</div></body></html>
"""
PORTAL_PAGE = """
<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<style>body{font-family:Arial;margin:0;background:#FFF5F5;color:#111}.header{background:#FF0000;color:#fff;padding:26px 16px;text-align:center}.header h1{margin:0;font-size:30px}.header p{margin:6px 0}.wrap{max-width:520px;margin:0 auto;padding:16px}.card{background:#fff;padding:18px;border-radius:16px;margin:12px 0}.pkg{border:2px solid #FFE5E5;border-radius:12px;padding:14px;margin:8px 0;display:flex;justify-content:space-between;align-items:center;cursor:pointer}.pkg.sel{border-color:#FF0000;background:#FFF1F1}.pkg b{font-size:16px}.price{font-size:20px;font-weight:900;color:#FF0000}input,select{padding:12px;border-radius:12px;border:2px solid #FFD6D6;width:100%;margin:6px 0;box-sizing:border-box}label{font-size:13px;font-weight:800}.btn{background:#FF0000;color:#fff;padding:14px;border:none;border-radius:12px;width:100%;font-weight:900;font-size:16px;cursor:pointer}.btn-black{background:#111}.tabs{display:flex;gap:8px}.tab{flex:1;padding:12px;text-align:center;border-radius:12px;background:#FFE5E5;font-weight:800;cursor:pointer}.tab.active{background:#FF0000;color:#fff}.footer{text-align:center;color:#64748B;font-size:12px;padding:12px}.err{background:#FFE5E5;color:#FF0000;padding:12px;border-radius:10px;font-weight:700}</style>
<script>function sel(id){document.querySelectorAll('.pkg').forEach(e=>e.classList.remove('sel'));document.getElementById('pkg-'+id).classList.add('sel');document.getElementById('pkg_id').value=id;document.getElementById('pkg_id2').value=id;}function show(t){document.getElementById('voucherBox').style.display=t=='voucher'?'block':'none';document.getElementById('momoBox').style.display=t=='momo'?'block':'none';document.getElementById('tabV').className='tab'+(t=='voucher'?' active':'');document.getElementById('tabM').className='tab'+(t=='momo'?' active':'');}</script></head>
<body><div class='header'><h1>📶 {{WIFI}} WiFi</h1><p>Fast Internet • Pay with MoMo or Voucher • Powered by RONCOM PRO</p></div>
<div class='wrap'>{{MSG}}
<div class='card'><h3 style='margin:0'>1️⃣ Choose Your Package</h3>{{PKGS}}</div>
<div class='card'><div class='tabs'><div id='tabV' class='tab active' onclick="show('voucher')">🎟️ I Have Voucher</div><div id='tabM' class='tab' onclick="show('momo')">📱 Pay with MoMo</div></div>
<div id='voucherBox' style='margin-top:12px'><form method='post' action='/portal/connect'><label>Enter Voucher Code</label><input name='code' placeholder='e.g. A1B2C3' required><input type='hidden' name='pkg_id' id='pkg_id' value=''><button class='btn'>CONNECT WITH VOUCHER →</button></form></div>
<div id='momoBox' style='display:none;margin-top:12px'><form method='post' action='/portal/pay'><input type='hidden' name='pkg_id' id='pkg_id2' value=''><label>Your MoMo Number</label><input name='phone' placeholder='e.g. 0771234567' required><label>Network</label><select name='network'><option>MTN MoMo</option><option>Airtel Money</option></select><button class='btn btn-black'>PAY WITH MoMo →</button></form></div></div>
<div class='card' style='text-align:center'><b>Need Help?</b><br>Call / WhatsApp Owner: {{OWNER_PHONE}}<br><span style='font-size:13px;color:#64748B'>Location: {{LOCATION}}</span></div>
<div class='footer'>Powered by RONCOM PRO • RONCOM Rates: MoMo 10% | Paper 3% • No monthly fee</div></div></body></html>
"""

@app.route('/')
def home():
    s=get_settings()
    return render(f"<div class='box'><h1 style='color:#FF0000;margin:0'>RONCOM <span style='color:#111'>PRO</span> - WiFi Billing System</h1><p>No monthly fee. Pay as you go with RONCOM: <b style='color:#FF0000'>MoMo {s['momo_pct']}% | Paper {s['paper_pct']}% | Agent {s['agent_pct']}%</b></p><a class='btn' href='/register'>Create Owner Account - FREE</a> <a class='btn btn-black' href='/login'>Owner Login</a> <a class='btn btn-grey' href='/portal'>📶 Customer Portal - Buy WiFi</a><p style='color:#64748B'>Super Admin: roncom256@gmail.com / roncom123</p></div>")

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); first=request.form.get('first_name','').strip(); last=request.form.get('last_name','').strip(); phone=request.form.get('phone','').strip(); wifi=request.form.get('wifi_name','').strip(); loc=request.form.get('location','').strip(); pw=request.form.get('password','')
        name=(first+" "+last).strip()
        err=""
        if email==SUPER_EMAIL: err="This email is reserved for RONCOM Super Admin"
        elif len(pw)<4: err="Password must be at least 4 characters"
        elif db().execute("SELECT * FROM owners WHERE phone=?", (phone,)).fetchone(): err="Phone already registered! Login instead."
        elif db().execute("SELECT * FROM owners WHERE email=?", (email,)).fetchone(): err="Email already registered! Login instead."
        if err: return render_template_string(REGISTER_CLEAN.replace("{{ERR}}", f"<div class='err'>{err}</div>"))
        d=db()
        d.execute("INSERT INTO owners(name,email,phone,wifi_name,location,password,status,created) VALUES(?,?,?,?,?,?,?,?)",(name,email,phone,wifi,loc,h(pw),"active",str(datetime.date.today()))); d.commit()
        oid=d.execute("SELECT id FROM owners WHERE phone=?", (phone,)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit()
        # ✅ SELLER AUTO-LOGIN -> SELLING DASHBOARD, NOT SUPER
        session['owner_id']=oid
        return redirect('/dashboard')
    return render_template_string(REGISTER_CLEAN.replace("{{ERR}}",""))

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        login_input=request.form.get('email','').strip().lower() or request.form.get('phone','').strip()
        pw=h(request.form['password'])
        o=db().execute("SELECT * FROM owners WHERE (email=? OR phone=?) AND password=?", (login_input, login_input, pw)).fetchone()
        if o:
            if o['status']!='active': return render_template_string(LOGIN_CLEAN.replace("{{ERR}}","<div class='err'>Suspended. Contact RONCOM.</div>"))
            session['owner_id']=o['id']
            # ✅ ROUTING: Super -> Super Dashboard, Seller -> Selling Dashboard
            if is_super(o): return redirect('/super-dashboard')
            return redirect('/dashboard')
        return render_template_string(LOGIN_CLEAN.replace("{{ERR}}","<div class='err'>Wrong email / password</div>"))
    return render_template_string(LOGIN_CLEAN.replace("{{ERR}}",""))
@app.route('/logout')
def logout(): session.clear(); return redirect('/')

@app.route('/portal')
def portal():
    d=db(); wifi=request.args.get('wifi','')
    owner=None
    if wifi: owner=d.execute("SELECT * FROM owners WHERE wifi_name=?", (wifi,)).fetchone()
    if not owner: owner=d.execute("SELECT * FROM owners WHERE email=?", (SUPER_EMAIL,)).fetchone()
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (owner['id'],)).fetchall()
    if not pkgs: pkgs=[{'id':1,'name':'Daily','price':1500,'duration':'24h'}]
    pkg_html=""
    for i,p in enumerate(pkgs):
        sel=" sel" if i==0 else ""
        pkg_html+=f"<div class='pkg{sel}' id='pkg-{p['id']}' onclick=\"sel({p['id']})\"><div><b>{p['name']}</b><br><span style='color:#64748B;font-size:13px'>{p['duration']} • High Speed</span></div><div class='price'>UGX {p['price']}</div></div>"
    html=PORTAL_PAGE.replace("{{WIFI}}", owner['wifi_name']).replace("{{PKGS}}", pkg_html).replace("{{OWNER_PHONE}}", owner['phone']).replace("{{LOCATION}}", owner['location'] or 'Mbarara').replace("{{MSG}}","")
    session['portal_owner']=owner['id']
    return html
@app.route('/portal/connect', methods=['POST'])
def portal_connect():
    code=request.form['code'].strip().upper()
    d=db(); v=d.execute("SELECT * FROM vouchers WHERE code=?", (code,)).fetchone()
    if not v: return PORTAL_PAGE.replace("{{WIFI}}","RONCOM").replace("{{PKGS}}","").replace("{{OWNER_PHONE}}","0700000000").replace("{{LOCATION}}","Mbarara").replace("{{MSG}}",f"<div class='err'>Invalid voucher: {code}</div>")
    if v['status']=='used': return PORTAL_PAGE.replace("{{WIFI}}","RONCOM").replace("{{PKGS}}","").replace("{{OWNER_PHONE}}","0700000000").replace("{{LOCATION}}","Mbarara").replace("{{MSG}}",f"<div class='err'>Voucher {code} already used</div>")
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,str(datetime.datetime.now()))); d.execute("UPDATE vouchers SET status='used' WHERE code=?", (code,)); d.commit()
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#FFF5F5;text-align:center;padding:40px}}.box{{background:#fff;padding:30px;border-radius:16px;max-width:400px;margin:0 auto}}.btn{{background:#FF0000;color:#fff;padding:12px 20px;border-radius:12px;text-decoration:none;display:inline-block;font-weight:800}}</style></head><body><div class='box'><h1 style='color:#00C853'>✅ Connected!</h1><p>Voucher <b>{code}</b><br>{v['package']} - UGX {v['price']}</p><a class='btn' href='/portal'>← Back to Portal</a></div></body></html>"
@app.route('/portal/pay', methods=['POST'])
def portal_pay():
    d=db(); pkg_id=request.form.get('pkg_id'); phone=request.form.get('phone')
    owner_id=session.get('portal_owner')
    if not owner_id: owner_id=d.execute("SELECT id FROM owners WHERE email=?", (SUPER_EMAIL,)).fetchone()[0]
    pkg=d.execute("SELECT * FROM packages WHERE id=?", (pkg_id,)).fetchone()
    if not pkg: pkg=d.execute("SELECT * FROM packages WHERE owner_id=? LIMIT 1", (owner_id,)).fetchone()
    s=get_settings(); fee, pct = calc_fee(pkg['price'], 'Mobile Money', s)
    code=secrets.token_hex(3).upper()
    d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(owner_id,code,pkg['name'],pkg['price'],'Mobile Money',fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
    d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(owner_id,pkg['price'],fee,pkg['price']-fee,'Mobile Money',f"MoMo Sale {code} - {pkg['name']} - {phone}",str(datetime.datetime.now())))
    d.commit()
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#FFF5F5;text-align:center;padding:20px}}.box{{background:#fff;padding:24px;border-radius:16px;max-width:420px;margin:0 auto}}input{{padding:12px;width:100%;border-radius:12px;border:2px solid #FFD6D6;margin:8px 0}}.btn{{background:#FF0000;color:#fff;padding:13px;border:none;border-radius:12px;width:100%;font-weight:900}}</style></head><body><div class='box'><h2>📱 MoMo Payment (Demo)</h2><p>Prompt sent to <b>{phone}</b> for <b>UGX {pkg['price']}</b> - {pkg['name']}</p><h1 style='color:#FF0000;letter-spacing:3px'>{code}</h1><form method='post' action='/portal/connect'><input name='code' value='{code}'><button class='btn'>CONNECT NOW →</button></form></div></body></html>"

def chart_data(d, owner_id, is_super_flag):
    days=[]
    for i in range(6,-1,-1):
        dt=datetime.date.today()-datetime.timedelta(days=i); ds=str(dt)
        if is_super_flag: amt=d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE created LIKE ?", (ds+'%',)).fetchone()['s']
        else: amt=d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE owner_id=? AND created LIKE ?", (owner_id, ds+'%')).fetchone()['s']
        days.append((ds[5:], amt))
    max_amt=max([x[1] for x in days] or [1])
    if max_amt==0: max_amt=1
    bars="".join([f"<div class='bar' style='height:{int(x[1]/max_amt*120)+8}px'><span>{x[1]:,}</span></div>" for x in days])
    labels="".join([f"<div>{x[0]}</div>" for x in days])
    return bars, labels

# --- SELLER DASHBOARD - SELLING ONLY ---
@app.route('/dashboard')
def dashboard():
    o=me()
    if not o: return redirect('/login')
    if is_super(o): return redirect('/super-dashboard')
    d=db(); s=get_settings(); today=str(datetime.date.today())
    bars, labels = chart_data(d, o['id'], False)
    v=d.execute("SELECT COUNT(*) c FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()['c']
    myfees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    myrev=d.execute("SELECT COALESCE(SUM(net),0) s FROM transactions WHERE owner_id=?", (o['id'],)).fetchone()['s']
    today_sales=d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE owner_id=? AND created LIKE ?", (o['id'], today+'%')).fetchone()['s']
    online=d.execute("SELECT COUNT(*) c FROM sessions WHERE owner_id=? AND online=1", (o['id'],)).fetchone()['c']
    recent=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 8", (o['id'],)).fetchall()
    top_users=d.execute("SELECT * FROM sessions WHERE owner_id=? AND online=1 ORDER BY data_used_mb DESC LIMIT 5", (o['id'],)).fetchall()
    c=f"""
    <div><h2 style='margin:0'>Welcome, {o['name']} 👋</h2><p style='color:#64748B'>{o['wifi_name']} • 📍 {o['location'] or ''} • {today} • Selling Dashboard</p></div>
    <div class='x-card'><h3>📈 Today's Sales</h3><h2>UGX {today_sales:,}</h2><p>Your sales today</p></div>
    <div class='x-card green'><h3>💰 My Revenue</h3><h2>UGX {myrev:,}</h2><p>After RONCOM fees</p></div>
    <div class='x-card'><h3>💸 Fees Paid to RONCOM</h3><h2 style='color:#FF0000'>UGX {myfees:,}</h2><p>MoMo {s['momo_pct']}% | Paper {s['paper_pct']}%</p></div>
    <div class='x-card blue'><h3>🟢 Online Now</h3><h2>{online}</h2><p>Vouchers: {v}</p></div>
    <div style='display:flex;gap:12px;flex-wrap:wrap'>
    <div class='box' style='flex:2;min-width:300px'><h3 style='margin:0'>📊 My Sales Last 7 Days</h3><div class='chart-bar'>{bars}</div><div class='bar-label'>{labels}</div></div>
    <div class='box' style='flex:1;min-width:260px'><h3 style='margin:0'>🔥 Top Data Users</h3><table><tr><th>Voucher</th><th>Data</th><th>IP</th></tr>
    """
    for u in top_users: c+=f"<tr><td><b>{u['voucher_code']}</b></td><td>{u['data_used_mb']} MB</td><td>{u['user_ip']}</td></tr>"
    if not top_users: c+="<tr><td colspan='3' style='color:#64748B'>No users online yet</td></tr>"
    c+="</table></div></div>"
    c+="<div class='box'><h3 style='margin:0'>🧾 My Recent Sales</h3><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>RONCOM Fee</th><th>You Get</th></tr>"
    for t in recent: c+=f"<tr><td>{t['created'][:16]}</td><td>{t['description']}</td><td>UGX {t['amount']}</td><td style='color:#FF0000'><b>UGX {t['fee']}</b></td><td>UGX {t['net']}</td></tr>"
    if not recent: c+="<tr><td colspan='5' style='color:#64748B'>No sales yet. Create a voucher to start selling.</td></tr>"
    c+="</table></div><a class='btn' href='/vouchers'>+ Create Voucher</a> <a class='btn btn-black' href='/tenants'>+ Add Tenant</a> <a class='btn btn-grey' href='/monitor'>Monitor Live</a> <a class='btn btn-grey' href='/packages'>Packages</a> <a class='btn btn-grey' href='/portal?wifi={o['wifi_name']}'>View My Portal</a>"
    return render(c,o)

# --- SUPER ADMIN DASHBOARD - YOU ONLY ---
@app.route('/super-dashboard')
def super_dashboard():
    o=me()
    if not o: return redirect('/login')
    if not is_super(o): return redirect('/dashboard')
    d=db(); s=get_settings(); today=str(datetime.date.today())
    bars, labels = chart_data(d, o['id'], True)
    owners=d.execute("SELECT * FROM owners").fetchall()
    total_fees=d.execute("SELECT COALESCE(SUM(fee),0) s FROM transactions").fetchone()['s']
    total_rev=d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions").fetchone()['s']
    total_v=d.execute("SELECT COUNT(*) c FROM vouchers").fetchone()['c']
    online=d.execute("SELECT COUNT(*) c FROM sessions WHERE online=1").fetchone()['c']
    today_sales=d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE created LIKE ?", (today+'%',)).fetchone()['s']
    recent=d.execute("SELECT t.*, ow.wifi_name, ow.name as owner_name FROM transactions t JOIN owners ow ON t.owner_id=ow.id ORDER BY t.id DESC LIMIT 8").fetchall()
    top_users=d.execute("SELECT * FROM sessions WHERE online=1 ORDER BY data_used_mb DESC LIMIT 5").fetchall()
    c=f"""
    <div style='display:flex;justify-content:space-between;align-items:center'><div><h2 style='margin:0'>👑 Super Admin Dashboard</h2><p style='color:#64748B;margin:4px 0'>Welcome back, RONCOM • {today} • RONCOM Rates: MoMo {s['momo_pct']}% | Paper {s['paper_pct']}%</p></div><a class='btn' href='/super/settings'>⚙️ Settings</a></div>
    <div class='x-card'><h3>📈 Today's Sales (All)</h3><h2>UGX {today_sales:,}</h2><p>All WiFi sellers today</p></div>
    <div class='x-card green'><h3>💰 Total Fees Earned</h3><h2 style='color:#FF0000'>UGX {total_fees:,}</h2><p>Your commission • Total Sales UGX {total_rev:,}</p></div>
    <div class='x-card black'><h3>🎟️ Total Vouchers</h3><h2>{total_v}</h2><p>All owners</p></div>
    <div class='x-card blue'><h3>🟢 Online Now</h3><h2>{online}</h2><p>Owners: {len(owners)-1}</p></div>
    <div style='display:flex;gap:12px;flex-wrap:wrap'>
    <div class='box' style='flex:2;min-width:300px'><h3 style='margin:0'>📊 Sales Last 7 Days — All Owners</h3><div class='chart-bar'>{bars}</div><div class='bar-label'>{labels}</div></div>
    <div class='box' style='flex:1;min-width:260px'><h3 style='margin:0'>🔥 Top Data Users</h3><table><tr><th>Voucher</th><th>Data</th><th>IP</th></tr>
    """
    for u in top_users: c+=f"<tr><td><b>{u['voucher_code']}</b></td><td>{u['data_used_mb']} MB</td><td>{u['user_ip']}</td></tr>"
    if not top_users: c+="<tr><td colspan='3' style='color:#64748B'>No users online yet</td></tr>"
    c+="</table></div></div>"
    c+="<div class='box'><h3 style='margin:0'>🧾 Recent Transactions — Live (All)</h3><table><tr><th>Date</th><th>Owner / WiFi</th><th>Description</th><th>Amount</th><th>Your Fee</th><th>Owner Gets</th></tr>"
    for t in recent: c+=f"<tr><td>{t['created'][:16]}</td><td>{t['owner_name']}<br><span style='color:#64748B'>{t['wifi_name']}</span></td><td>{t['description']}</td><td>UGX {t['amount']}</td><td><b style='color:#FF0000'>UGX {t['fee']}</b></td><td>UGX {t['net']}</td></tr>"
    if not recent: c+="<tr><td colspan='6' style='color:#64748B'>No transactions yet</td></tr>"
    c+="</table></div>"
    c+="<div class='box'><h3>All WiFi Owners</h3><table><tr><th>Name</th><th>WiFi</th><th>Email</th><th>Phone</th><th>Status</th><th>Action</th></tr>"
    for x in owners:
        if x['email']!=SUPER_EMAIL:
            b="<span class='badge bg'>Active</span>" if x['status']=='active' else "<span class='badge br'>Suspended</span>"
            c+=f"<tr><td><b>{x['name']}</b></td><td>{x['wifi_name']}</td><td>{x['email'] or ''}</td><td>{x['phone']}</td><td>{b}</td><td><a class='btn' href='/super/view/{x['id']}'>View</a></td></tr>"
    return render(c+"</table></div>",o)

@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o=me()
    if not o: return redirect('/login')
    d=db(); s=get_settings()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?", (request.form['package_id'], o['id'])).fetchone()
        if not pkg: return render("<div class='box'><p style='color:red'>Invalid package</p></div>",o)
        typ=request.form['type']; fee, pct = calc_fee(pkg['price'], typ, s)
        code=secrets.token_hex(3).upper()
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(o['id'],code,pkg['name'],pkg['price'],typ,fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
        d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],pkg['price'],fee,pkg['price']-fee,typ,f"Voucher {code} - {pkg['name']} - {pct}% fee",str(datetime.datetime.now())))
        d.commit(); return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 100", (o['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']} - {p['duration']}</option>" for p in pkgs]) or "<option value=''>No packages</option>"
    preview=""
    for p in pkgs:
        momo_fee=round(p['price']*s['momo_pct']/100); paper_fee=round(p['price']*s['paper_pct']/100)
        preview+=f"<tr><td>{p['name']} - UGX {p['price']}</td><td>MoMo {s['momo_pct']}% = {momo_fee} | You keep {p['price']-momo_fee}</td><td>Paper {s['paper_pct']}% = {paper_fee} | You keep {p['price']-paper_fee}</td></tr>"
    c=f"<div class='box'><h2>Vouchers - RONCOM Rates</h2><p>MoMo <b>{s['momo_pct']}%</b> | Paper <b>{s['paper_pct']}%</b> | Agent <b>{s['agent_pct']}%</b></p><table><tr><th>Package</th><th>If MoMo</th><th>If Paper</th></tr>{preview}</table><br><form method='post'><label>Select Package</label><select name='package_id'>{opts}</select><label>Type</label><select name='type'><option>Mobile Money</option><option>Paper</option><option>Agent</option></select><button class='btn'>Generate Voucher</button></form></div><div class='box'><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>RONCOM Fee</th><th>You Get</th><th>Status</th></tr>"
    for v in vs: c+=f"<tr><td><b>{v['code']}</b></td><td>{v['package']}</td><td>{v['price']}</td><td>{v['type']}</td><td style='color:#FF0000'><b>{v['fee']}</b></td><td>{v['owner_gets']}</td><td>{v['status']}</td></tr>"
    return render(c+"</table></div>",o)
@app.route('/packages', methods=['GET','POST'])
def packages():
    o=me()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],request.form['duration'])); d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?", (o['id'],)).fetchall()
    s=get_settings()
    c=f"<div class='box'><h2>📦 Packages</h2><p>MoMo {s['momo_pct']}% | Paper {s['paper_pct']}%</p><form method='post'><label>Package Name</label><input name='name' placeholder='e.g. Daily Fast' required><label>Price UGX</label><input name='price' type='number' placeholder='e.g. 1500' required><label>Duration</label><select name='duration'><option value='3h'>3 Hours</option><option value='24h'>24 Hours / Daily</option><option value='3d'>3 Days</option><option value='7d'>Weekly</option><option value='30d'>Monthly</option></select><button class='btn'>Add Package</button></form></div><div class='box'><table><tr><th>Name</th><th>Price</th><th>Duration</th><th>MoMo Fee</th><th>Paper Fee</th><th>Action</th></tr>"
    for p in ps: c+=f"<tr><td>{p['name']}</td><td>UGX {p['price']}</td><td>{p['duration']}</td><td>{round(p['price']*s['momo_pct']/100)}</td><td>{round(p['price']*s['paper_pct']/100)}</td><td><a class='btn btn-red' href='/package/delete/{p['id']}'>Delete</a></td></tr>"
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
    return render(content+"</table></div>",o)
@app.route('/disconnect/<int:id>')
def disc(id):
    o=me(); d=db()
    if is_super(o): d.execute("UPDATE sessions SET online=0 WHERE id=?", (id,))
    else: d.execute("UPDATE sessions SET online=0 WHERE id=? AND owner_id=?", (id,o['id']))
    d.commit(); return redirect('/monitor')
@app.route('/connect')
def connect(): return redirect('/portal')
@app.route('/super')
def super_admin():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    return redirect('/super-dashboard')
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
    return render(f"<div class='box'><h2>{ow['name']} - {ow['wifi_name']}</h2><p>Email: {ow['email'] or ''} | Phone: {ow['phone']} | Location: {ow['location'] or ''} | Status: {ow['status']}</p><div class='card'><h3>VOUCHERS</h3><h2>{vc}</h2></div><div class='card'><h3>YOUR FEES</h3><h2 style='color:#FF0000'>UGX {fees}</h2></div><div class='card green'><h3>THEIR REVENUE</h3><h2>UGX {rev}</h2></div><div class='card black'><h3>ONLINE</h3><h2>{online}</h2></div><br><br><a class='btn btn-red' href='/super/suspend/{id}'>Suspend</a> <a class='btn btn-green' href='/super/activate/{id}'>Activate</a> <a class='btn btn-black' href='/super/reset/{id}'>Reset to 1234</a> <a class='btn btn-red' href='/super/delete/{id}' onclick=\"return confirm('Delete this owner?')\">Delete</a><br><br><a href='/super-dashboard'>← Back to Super Dashboard</a></div>",o)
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
    d.execute("DELETE FROM owners WHERE id=?", (id,)); d.commit(); return redirect('/super-dashboard')
@app.route('/super/vouchers')
def super_vouchers():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); q=request.args.get('q','')
    if q: vs=d.execute("SELECT v.*, ow.wifi_name, ow.name as owner_name FROM vouchers v JOIN owners ow ON v.owner_id=ow.id WHERE v.code LIKE ? OR ow.wifi_name LIKE ? OR ow.phone LIKE ? ORDER BY v.id DESC LIMIT 200", (f'%{q}%',f'%{q}%',f'%{q}%')).fetchall()
    else: vs=d.execute("SELECT v.*, ow.wifi_name, ow.name as owner_name FROM vouchers v JOIN owners ow ON v.owner_id=ow.id ORDER BY v.id DESC LIMIT 200").fetchall()
    c=f"<div class='box'><h2>🎟️ All Vouchers</h2><form><input name='q' value='{q}' placeholder='Search code / WiFi / phone'><button class='btn'>Search</button></form><table><tr><th>Code</th><th>Owner / WiFi</th><th>Package</th><th>Price</th><th>Type</th><th>Your Fee</th><th>Status</th><th>Date</th></tr>"
    for v in vs: c+=f"<tr><td><b>{v['code']}</b></td><td>{v['owner_name']}<br>{v['wifi_name']}</td><td>{v['package']}</td><td>{v['price']}</td><td>{v['type']}</td><td style='color:#FF0000'><b>{v['fee']}</b></td><td>{v['status']}</td><td>{v['created']}</td></tr>"
    return render(c+"</table></div>",o)
@app.route('/super/monitor')
def super_monitor():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db(); s=d.execute("SELECT s.*, ow.wifi_name FROM sessions s JOIN owners ow ON s.owner_id=ow.id WHERE s.online=1 ORDER BY s.id DESC").fetchall()
    c=f"<div class='box'><h2>📡 All Online Users</h2><p>Online: <b>{len(s)}</b></p><table><tr><th>WiFi</th><th>Voucher</th><th>IP</th><th>Data</th><th>Started</th><th>Action</th></tr>"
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
    c=f"<div class='box'><h2>💸 Fee Report - RONCOM % Model</h2><form><input type='date' name='date' value='{date}'><button class='btn'>Filter</button> <a class='btn btn-grey' href='/super/fees'>Clear</a></form><h2 style='color:#FF0000'>Total Fees: UGX {total}</h2><table><tr><th>Date</th><th>Owner / WiFi</th><th>Description</th><th>Amount</th><th>Your Fee</th><th>Owner Gets</th></tr>"
    for t in ts: c+=f"<tr><td>{t['created']}</td><td>{t['owner_name']}<br>{t['wifi_name']}</td><td>{t['description']}</td><td>{t['amount']}</td><td><b style='color:#FF0000'>{t['fee']}</b></td><td>{t['net']}</td></tr>"
    return render(c+"</table></div>",o)
@app.route('/super/settings', methods=['GET','POST'])
def super_settings():
    o=me()
    if not is_super(o): return redirect('/dashboard')
    d=db()
    if request.method=='POST':
        d.execute("UPDATE settings SET momo_pct=?, paper_pct=?, agent_pct=?, sms_fee=? WHERE id=1", (request.form['momo_pct'], request.form['paper_pct'], request.form['agent_pct'], request.form['sms_fee'])); d.commit(); return redirect('/super/settings')
    s=get_settings()
    return render(f"<div class='box'><h2>⚙️ Settings - RONCOM Rates</h2><form method='post'><label>MoMo % - RONCOM is 10%</label><input name='momo_pct' type='number' value='{s['momo_pct']}' required><label>Paper % - RONCOM is 3%</label><input name='paper_pct' type='number' value='{s['paper_pct']}' required><label>Agent % - RONCOM is 3%</label><input name='agent_pct' type='number' value='{s['agent_pct']}' required><label>SMS Fee UGX - RONCOM is 35</label><input name='sms_fee' type='number' value='{s['sms_fee']}' required><button class='btn'>Save RONCOM Rates</button></form></div>",o)
@app.route('/transactions')
def trans():
    o=me(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 100", (o['id'],)).fetchall()
    c="<div class='box'><h2>Transactions - RONCOM % Fees</h2><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>RONCOM Fee</th><th>You Get</th></tr>"
    for t in ts: c+=f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']}</td><td style='color:#FF0000'><b>{t['fee']}</b></td><td><b>{t['net']}</b></td></tr>"
    return render(c+"</table></div>",o)
@app.route('/fees')
def fees():
    o=me(); d=db(); ts=d.execute("SELECT * FROM transactions WHERE owner_id=?", (o['id'],)).fetchall()
    total=sum(t['fee'] for t in ts); s=get_settings()
    return render(f"<div class='box'><h2>Fees You Paid to RONCOM</h2><h1 style='color:#FF0000'>UGX {total}</h1><p>RONCOM Rates: MoMo {s['momo_pct']}% | Paper {s['paper_pct']}% | Agent {s['agent_pct']}%</p></div>",o)

if __name__=='__main__':
    app.run(host='0.0.0.0', port=5000)
