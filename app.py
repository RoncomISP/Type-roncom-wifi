# RONCOM PRO - MERGED
# Seller: /dashboard | Super: /super-dashboard (roncom256@gmail.com) | YouTube Red #FF0000 LOCKED
# Merged: App1 (auth, fees, vouchers, tenants, monitor, portal, super) + App2 (router, MikroTik scripts,
# analytics, support, sales, float, users, agent-pos, disbursements, remote, settings/*, captive)
import sqlite3, secrets, hashlib, datetime, os, random
from flask import Flask, request, redirect, session, render_template_string, g
app=Flask(__name__); app.secret_key=os.environ.get("SECRET_KEY","roncom-merged-2026")
DB=os.environ.get("DB","roncom.db"); SUPER_EMAIL="roncom256@gmail.com"
def db():
    if 'db' not in g:
        g.db=sqlite3.connect(DB); g.db.row_factory=sqlite3.Row
    return g.db
@app.teardown_appcontext
def close(e):
    d=g.pop('db',None)
    if d: d.close()
def h(p): return hashlib.sha256(p.encode()).hexdigest()
def init():
    d=sqlite3.connect(DB); c=d.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY,momo_pct INTEGER DEFAULT 10,paper_pct INTEGER DEFAULT 3,agent_pct INTEGER DEFAULT 3,sms_fee INTEGER DEFAULT 35);
    CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,phone TEXT UNIQUE,wifi_name TEXT,location TEXT,password TEXT,status TEXT DEFAULT 'active',created TEXT);
    CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY,owner_id INTEGER,code TEXT UNIQUE,package TEXT,price INTEGER,type TEXT,fee INTEGER,owner_gets INTEGER,status TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS tenants(id INTEGER PRIMARY KEY,owner_id INTEGER,name TEXT,phone TEXT,room TEXT,plan TEXT,price INTEGER,due_date TEXT,paid INTEGER DEFAULT 0,status TEXT DEFAULT 'active');
    CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,owner_id INTEGER,voucher_code TEXT,user_ip TEXT,data_used_mb INTEGER DEFAULT 0,online INTEGER DEFAULT 1,started TEXT);
    CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY,owner_id INTEGER,name TEXT,price INTEGER,duration TEXT);
    CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY,owner_id INTEGER,amount INTEGER,fee INTEGER,net INTEGER,type TEXT,description TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS disbursements(id INTEGER PRIMARY KEY,owner_id INTEGER,phone TEXT,payee TEXT,amount INTEGER,method TEXT,status TEXT,created_at TEXT);
    CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY,owner_id INTEGER,subject TEXT,customer TEXT,priority TEXT,status TEXT DEFAULT 'OPEN',created TEXT);
    """)
    if not c.execute("SELECT * FROM settings WHERE id=1").fetchone(): c.execute("INSERT INTO settings VALUES(1,10,3,3,35)")
    if not c.execute("SELECT * FROM owners WHERE email=?",(SUPER_EMAIL,)).fetchone():
        c.execute("INSERT INTO owners(name,email,phone,wifi_name,location,password,created) VALUES(?,?,?,?,?,?,?)",("RONCOM Super Admin",SUPER_EMAIL,"0700000000","RONCOM","Mbarara",h("roncom123"),str(datetime.date.today())))
        oid=c.execute("SELECT id FROM owners WHERE email=?",(SUPER_EMAIL,)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            c.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
    d.commit(); d.close()
init()
def get_settings():
    d=sqlite3.connect(DB); d.row_factory=sqlite3.Row; s=d.execute("SELECT * FROM settings WHERE id=1").fetchone(); d.close(); return s
def me():
    return db().execute("SELECT * FROM owners WHERE id=?",(session['owner_id'],)).fetchone() if 'owner_id' in session else None
def is_super(o): return bool(o and o['email']==SUPER_EMAIL)
def calc_fee(price,typ,s):
    pct=s['momo_pct'] if typ=='Mobile Money' else s['agent_pct'] if typ=='Agent' else s['paper_pct']
    return round(price*pct/100),pct
def kv(k,default=""):
    r=db().execute("SELECT value FROM kv WHERE key=?",(k,)).fetchone(); return r[0] if r else default
def setkv(k,v): db().execute("INSERT OR REPLACE INTO kv VALUES(?,?)",(k,v)); db().commit()

BASE="""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>RONCOM PRO</title><style>
body{font-family:Arial;background:#F8F9FA;color:#111;margin:0}.topbar{background:#fff;padding:14px 20px;font-weight:900;font-size:24px;color:#FF0000;box-shadow:0 2px 12px rgba(0,0,0,.06);display:flex;justify-content:space-between;position:sticky;top:0;z-index:10}.topbar span{color:#111}.topbar a{font-size:13px;color:#FF0000;text-decoration:none;font-weight:800}
.sidebar{width:240px;background:#FF0000;position:fixed;top:56px;bottom:0;padding:16px;overflow-y:auto;box-sizing:border-box}.sidebar a{color:#fff;display:block;padding:10px 12px;text-decoration:none;border-radius:12px;margin:4px 0;font-size:14px;font-weight:600;background:rgba(0,0,0,.15)}.sidebar a:hover{background:#fff;color:#FF0000}.sidebar .sec{color:#FFE600;font-size:11px;font-weight:900;letter-spacing:1.5px;margin:16px 8px 6px}
.main{margin-left:240px;padding:20px}.x-card{background:#fff;padding:20px;border-radius:16px;display:inline-block;min-width:200px;margin:6px;box-shadow:0 2px 12px rgba(0,0,0,.06);border-left:5px solid #FF0000;vertical-align:top}.x-card h3{margin:0;font-size:12px;color:#64748B;text-transform:uppercase}.x-card h2{margin:8px 0;font-size:26px}
.btn{background:#FF0000;color:#fff;padding:11px 18px;border:none;border-radius:12px;text-decoration:none;display:inline-block;font-weight:800;cursor:pointer}.btn-black{background:#111}.btn-green{background:#00C853}.btn-grey{background:#FFE5E5;color:#111}
input,select,textarea{padding:11px;border-radius:12px;border:2px solid #E5E7EB;width:100%;margin:6px 0;box-sizing:border-box}input:focus,select:focus{border-color:#FF0000;outline:none}label{font-size:13px;font-weight:800}
table{width:100%;border-collapse:collapse;background:#fff}th{background:#FF0000;color:#fff;padding:12px;text-align:left}td{padding:11px;border-bottom:1px solid #F1F5F9}
.box{background:#fff;padding:20px;border-radius:16px;margin:12px 0;box-shadow:0 2px 12px rgba(0,0,0,.06)}pre{background:#111;color:#eee;padding:14px;border-radius:10px;overflow:auto;max-height:360px;font-size:12px;white-space:pre-wrap}
.badge{padding:4px 10px;border-radius:20px;font-size:12px;font-weight:800}.bg{background:#DCFCE7}.br{background:#FFE5E5;color:#FF0000}
.chart-bar{display:flex;align-items:flex-end;gap:12px;height:140px}.bar{flex:1;background:#FF0000;border-radius:8px 8px 0 0;min-height:8px;position:relative}.bar span{position:absolute;top:-22px;left:50%;transform:translateX(-50%);font-size:11px;font-weight:800}.bar-label{display:flex;gap:12px}.bar-label div{flex:1;text-align:center;font-size:11px;color:#64748B}
@media(max-width:750px){.sidebar{position:relative;width:100%;top:0}.main{margin-left:0}}
</style><script>function copyScript(id,m){navigator.clipboard.writeText(document.getElementById(id).innerText);document.getElementById(m).innerText='Copied!'}</script></head>
<body><div class='topbar'><div>RONCOM <span>PRO</span></div><div><a href='/'>Home</a> <a href='/portal'>Customer Portal</a> <a href='/dashboard'>Dashboard</a></div></div>
<div class='sidebar'><div class='sec'>MAIN</div><a href='/dashboard'>Dashboard</a><a href='/router'>Router</a><a href='/router/script'>MikroTik Configs</a><a href='/analytics'>Usage Analytics</a><a href='/support'>Support Hub</a>
<div class='sec'>SALES</div><a href='/sales'>Sales Overview</a><a href='/vouchers'>Vouchers</a><a href='/transactions'>Transactions</a><a href='/sales/disbursements'>Disbursements</a><a href='/agent-pos'>Agent PoS</a>
<div class='sec'>BUSINESS</div><a href='/tenants'>Rent / Tenants</a><a href='/monitor'>Monitor Live</a><a href='/packages'>Packages</a><a href='/fees'>My Fees</a><a href='/float'>Float</a><a href='/float/topup'>Top Up Float</a><a href='/remote'>Remote Access</a>
<div class='sec'>USERS</div><a href='/users/staff'>Staff</a><a href='/users/customers'>Customers</a><a href='/users/roles'>Roles</a>
<div class='sec'>SETTINGS</div><a href='/settings'>Profile</a><a href='/settings/general'>General</a><a href='/settings/wifi'>WiFi</a><a href='/settings/routers'>Routers</a><a href='/settings/captive'>Captive Templates</a><a href='/settings/sms'>SMS</a><a href='/settings/payments'>Payments</a><a href='/settings/gateways'>Gateways</a><a href='/settings/advanced'>Advanced</a>
{% if super %}<div class='sec'>SUPER ADMIN</div><a href='/super-dashboard'>Super Dashboard</a><a href='/super/vouchers'>All Vouchers</a><a href='/super/monitor'>All Online</a><a href='/super/fees'>Fee Report</a><a href='/super/settings'>RONCOM Rates</a>{% endif %}
<div class='sec'>ACCOUNT</div><a href='/logout'>Logout</a></div><div class='main'>{{content|safe}}</div></body></html>"""
def render(c,o=None): return render_template_string(BASE,content=c,super=is_super(o))
def auth_page(title,fields,btn,extra,err=""):
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;margin:0;background:#0F0F0F;color:#fff}}.top{{padding:18px 24px;font-weight:900;font-size:30px;color:#FF0000}}.top span{{color:#fff}}.wrap{{max-width:420px;margin:20px auto;padding:0 20px}}label{{display:block;font-weight:700;margin:14px 0 6px}}input{{width:100%;padding:13px;border-radius:8px;border:none;background:#1A1A1A;color:#fff;box-sizing:border-box}}.btn{{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:8px;font-weight:900;margin-top:20px}}.err{{background:#FF0000;padding:12px;border-radius:8px;text-align:center}}a{{color:#FF0000}}</style></head><body><div class='top'>RONCOM <span>PRO</span></div><div class='wrap'><h1 style='text-align:center'>{title}</h1>{('<div class=err>'+err+'</div>') if err else ''}<form method='post'>{fields}<button class='btn'>{btn}</button></form>{extra}</div></body></html>"

@app.route('/')
def home():
    s=get_settings(); return render(f"<div class='box'><h1 style='color:#FF0000'>RONCOM <span style='color:#111'>PRO</span> WiFi Billing</h1><p>MoMo {s['momo_pct']}% | Paper {s['paper_pct']}% | Agent {s['agent_pct']}%</p><a class='btn' href='/register'>Create Account</a> <a class='btn btn-black' href='/login'>Login</a> <a class='btn btn-grey' href='/portal'>Customer Portal</a></div>",me())
@app.route('/register',methods=['GET','POST'])
def register():
    fields="".join([f"<label>{l}</label><input name='{n}' type='{t}' placeholder='{p}' required>" for l,n,t,p in [("Email","email","email","you@email.com"),("First Name","first_name","text","John"),("Last Name","last_name","text","Doe"),("Phone","phone","text","0771234567"),("WiFi Name","wifi_name","text","JOHN-WIFI"),("Location","location","text","Mbarara"),("Password","password","password","")]])
    if request.method=='POST':
        f=request.form; email=f['email'].strip().lower(); phone=f['phone'].strip()
        err="Reserved for Super Admin" if email==SUPER_EMAIL else "Phone/Email already registered" if db().execute("SELECT * FROM owners WHERE phone=? OR email=?",(phone,email)).fetchone() else ""
        if err: return auth_page("Create an account",fields,"Create Account","<p>Already have account? <a href='/login'>Login</a></p>",err)
        d=db(); d.execute("INSERT INTO owners(name,email,phone,wifi_name,location,password,created) VALUES(?,?,?,?,?,?,?)",(f['first_name']+" "+f['last_name'],email,phone,f['wifi_name'],f['location'],h(f['password']),str(datetime.date.today()))); d.commit()
        oid=d.execute("SELECT id FROM owners WHERE phone=?",(phone,)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("3 Days",3000,"3d"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]: d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit(); session['owner_id']=oid; return redirect('/dashboard')
    return auth_page("Create an account",fields,"Create Account","<p>Already have account? <a href='/login'>Login</a></p>")
@app.route('/login',methods=['GET','POST'])
def login():
    fields="<label>Email</label><input name='email' required><label>Password</label><input name='password' type='password' required>"
    if request.method=='POST':
        u=request.form['email'].strip().lower(); o=db().execute("SELECT * FROM owners WHERE (email=? OR phone=?) AND password=?",(u,u,h(request.form['password']))).fetchone()
        if o and o['status']=='active': session['owner_id']=o['id']; return redirect('/super-dashboard' if is_super(o) else '/dashboard')
        return auth_page("Welcome Back",fields,"Login","<p>No account? <a href='/register'>Create</a></p>","Wrong email/password or suspended")
    return auth_page("Welcome Back",fields,"Login","<p>No account? <a href='/register'>Create</a> | <a href='/portal'>Buy WiFi</a></p>")
@app.route('/logout')
def logout(): session.clear(); return redirect('/')

# Portal
@app.route('/portal')
def portal():
    d=db(); owner=d.execute("SELECT * FROM owners WHERE wifi_name=?",(request.args.get('wifi',''),)).fetchone() or d.execute("SELECT * FROM owners WHERE email=?",(SUPER_EMAIL,)).fetchone()
    session['portal_owner']=owner['id']; pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?",(owner['id'],)).fetchall()
    cards="".join([f"<div style='border:2px solid #FFE5E5;border-radius:12px;padding:14px;margin:8px 0;display:flex;justify-content:space-between'><b>{p['name']}<br><small>{p['duration']}</small></b><b style='color:#FF0000'>UGX {p['price']:,}</b></div>" for p in pkgs])
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']:,}</option>" for p in pkgs])
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#FFF5F5;margin:0}}.h{{background:#FF0000;color:#fff;padding:26px;text-align:center}}.w{{max-width:520px;margin:auto;padding:16px}}.card{{background:#fff;padding:18px;border-radius:16px;margin:12px 0}}input,select{{width:100%;padding:12px;margin:6px 0;box-sizing:border-box}}.btn{{background:#FF0000;color:#fff;width:100%;padding:14px;border:none;border-radius:12px;font-weight:900}}</style></head><body><div class='h'><h1>{owner['wifi_name']} WiFi</h1><p>Pay with MoMo or Voucher</p></div><div class='w'><div class='card'><h3>Choose Package</h3>{cards}</div><div class='card'><form method='post' action='/portal/connect'><label>Voucher Code</label><input name='code' required><button class='btn'>CONNECT</button></form><hr><form method='post' action='/portal/pay'><select name='pkg_id'>{opts}</select><input name='phone' placeholder='MoMo number' required><select name='network'><option>MTN MoMo</option><option>Airtel Money</option></select><button class='btn' style='background:#111'>PAY WITH MoMo</button></form></div><div class='card'>Help: {owner['phone']} | {owner['location']}</div></div></body></html>"
@app.route('/portal/connect',methods=['POST'])
def portal_connect():
    code=request.form['code'].strip().upper(); d=db(); v=d.execute("SELECT * FROM vouchers WHERE code=?",(code,)).fetchone()
    if not v or v['status']=='used': return f"<h2 style='font-family:Arial;color:#FF0000'>Invalid/used voucher {code}</h2><a href='/portal'>Back</a>"
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,str(datetime.datetime.now()))); d.execute("UPDATE vouchers SET status='used' WHERE code=?",(code,)); d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px'><h1 style='color:#00C853'>Connected!</h1><p>{code} - {v['package']}</p><a href='/portal'>Portal</a></div>"
@app.route('/portal/pay',methods=['POST'])
def portal_pay():
    d=db(); oid=session.get('portal_owner') or d.execute("SELECT id FROM owners WHERE email=?",(SUPER_EMAIL,)).fetchone()[0]
    pkg=d.execute("SELECT * FROM packages WHERE id=?",(request.form.get('pkg_id'),)).fetchone() or d.execute("SELECT * FROM packages WHERE owner_id=? LIMIT 1",(oid,)).fetchone()
    s=get_settings(); fee,_=calc_fee(pkg['price'],'Mobile Money',s); code=secrets.token_hex(3).upper()
    d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(oid,code,pkg['name'],pkg['price'],'Mobile Money',fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
    d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(oid,pkg['price'],fee,pkg['price']-fee,'Mobile Money',f"MoMo {code} {pkg['name']} {request.form.get('phone')}",str(datetime.datetime.now()))); d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px'><h2>MoMo Demo - UGX {pkg['price']:,}</h2><h1 style='color:#FF0000'>{code}</h1><form method='post' action='/portal/connect'><input name='code' value='{code}'><button>CONNECT</button></form></div>"

def chart(d,oid,super_flag):
    days=[]
    for i in range(6,-1,-1):
        ds=str(datetime.date.today()-datetime.timedelta(days=i))
        amt=(d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE created LIKE ?",(ds+'%',)) if super_flag else d.execute("SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE owner_id=? AND created LIKE ?",(oid,ds+'%'))).fetchone()['s']; days.append((ds[5:],amt))
    m=max([x[1] for x in days]+[1]) or 1
    return "".join([f"<div class='bar' style='height:{int(x[1]/m*110)+8}px'><span>{x[1]:,}</span></div>" for x in days]),"".join([f"<div>{x[0]}</div>" for x in days])
def need():
    o=me(); return o
@app.route('/dashboard')
def dashboard():
    o=need()
    if not o: return redirect('/login')
    if is_super(o): return redirect('/super-dashboard')
    d=db(); s=get_settings(); today=str(datetime.date.today()); bars,labels=chart(d,o['id'],False)
    q=lambda sql,p=(o['id'],): d.execute(sql,p).fetchone()[0]
    recent=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 8",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{t['created'][:16]}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td style='color:#FF0000'>{t['fee']:,}</td><td>{t['net']:,}</td></tr>" for t in recent]) or "<tr><td colspan=5>No sales yet</td></tr>"
    return render(f"<h2>Welcome, {o['name']}</h2><p>{o['wifi_name']} | {o['location']}</p><div class='x-card'><h3>Today Sales</h3><h2>UGX {q('SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=? AND created LIKE ?',(o['id'],today+'%')):,}</h2></div><div class='x-card'><h3>My Revenue</h3><h2>UGX {q('SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?'):,}</h2></div><div class='x-card'><h3>Fees to RONCOM</h3><h2 style='color:#FF0000'>UGX {q('SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?'):,}</h2><p>MoMo {s['momo_pct']}% Paper {s['paper_pct']}%</p></div><div class='x-card'><h3>Online</h3><h2>{q('SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1')}</h2></div><div class='box'><h3>Sales 7 Days</h3><div class='chart-bar'>{bars}</div><div class='bar-label'>{labels}</div></div><div class='box'><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>Fee</th><th>You Get</th></tr>{rows}</table></div><a class='btn' href='/vouchers'>+ Voucher</a> <a class='btn btn-black' href='/agent-pos'>Agent PoS</a>",o)
@app.route('/super-dashboard')
def super_dashboard():
    o=need()
    if not o: return redirect('/login')
    if not is_super(o): return redirect('/dashboard')
    d=db(); bars,labels=chart(d,o['id'],True); owners=d.execute("SELECT * FROM owners WHERE email!=?",(SUPER_EMAIL,)).fetchall()
    total=lambda sql: d.execute(sql).fetchone()[0]
    rows="".join([f"<tr><td>{x['name']}</td><td>{x['wifi_name']}</td><td>{x['email']}</td><td>{x['phone']}</td><td>{x['status']}</td><td><a class='btn' href='/super/view/{x['id']}'>View</a></td></tr>" for x in owners])
    recent=d.execute("SELECT t.*,ow.wifi_name FROM transactions t JOIN owners ow ON t.owner_id=ow.id ORDER BY t.id DESC LIMIT 8").fetchall()
    rrows="".join([f"<tr><td>{t['created'][:16]}</td><td>{t['wifi_name']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td style='color:#FF0000'>{t['fee']:,}</td></tr>" for t in recent])
    return render(f"<h2>Super Admin</h2><div class='x-card'><h3>Total Fees Earned</h3><h2 style='color:#FF0000'>UGX {total('SELECT COALESCE(SUM(fee),0) FROM transactions'):,}</h2></div><div class='x-card'><h3>Total Sales</h3><h2>UGX {total('SELECT COALESCE(SUM(amount),0) FROM transactions'):,}</h2></div><div class='x-card'><h3>Owners</h3><h2>{len(owners)}</h2></div><div class='x-card'><h3>Online</h3><h2>{total('SELECT COUNT(*) FROM sessions WHERE online=1')}</h2></div><div class='box'><div class='chart-bar'>{bars}</div><div class='bar-label'>{labels}</div></div><div class='box'><h3>Recent</h3><table><tr><th>Date</th><th>WiFi</th><th>Desc</th><th>Amount</th><th>Fee</th></tr>{rrows}</table></div><div class='box'><h3>Owners</h3><table><tr><th>Name</th><th>WiFi</th><th>Email</th><th>Phone</th><th>Status</th><th></th></tr>{rows}</table></div>",o)

# Core seller pages
@app.route('/vouchers',methods=['GET','POST'])
def vouchers():
    o=need()
    if not o: return redirect('/login')
    d=db(); s=get_settings()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?",(request.form['package_id'],o['id'])).fetchone()
        if pkg:
            typ=request.form['type']; fee,pct=calc_fee(pkg['price'],typ,s); code=secrets.token_hex(3).upper()
            d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(o['id'],code,pkg['name'],pkg['price'],typ,fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
            d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],pkg['price'],fee,pkg['price']-fee,typ,f"Voucher {code} {pkg['name']} {pct}%",str(datetime.datetime.now()))); d.commit()
        return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?",(o['id'],)).fetchall(); vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 100",(o['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} UGX {p['price']:,}</option>" for p in pkgs])
    rows="".join([f"<tr><td><b>{v['code']}</b></td><td>{v['package']}</td><td>{v['price']:,}</td><td>{v['type']}</td><td style='color:#FF0000'>{v['fee']:,}</td><td>{v['owner_gets']:,}</td><td>{v['status']}</td></tr>" for v in vs])
    return render(f"<div class='box'><h2>Vouchers</h2><form method='post'><select name='package_id'>{opts}</select><select name='type'><option>Mobile Money</option><option>Paper</option><option>Agent</option></select><button class='btn'>Generate</button></form></div><div class='box'><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>Fee</th><th>You Get</th><th>Status</th></tr>{rows}</table></div>",o)
@app.route('/packages',methods=['GET','POST'])
def packages():
    o=need()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST': d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],request.form['duration'])); d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{p['name']}</td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td><a href='/package/delete/{p['id']}'>Delete</a></td></tr>" for p in ps])
    return render(f"<div class='box'><h2>Packages</h2><form method='post'><input name='name' required placeholder='Name'><input name='price' type='number' required placeholder='Price'><select name='duration'><option>3h</option><option>24h</option><option>3d</option><option>7d</option><option>30d</option></select><button class='btn'>Add</button></form><table><tr><th>Name</th><th>Price</th><th>Duration</th><th></th></tr>{rows}</table></div>",o)
@app.route('/package/delete/<int:id>')
def del_pkg(id):
    o=need(); db().execute("DELETE FROM packages WHERE id=? AND owner_id=?",(id,o['id'])); db().commit(); return redirect('/packages')
@app.route('/tenants',methods=['GET','POST'])
def tenants():
    o=need()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST': d.execute("INSERT INTO tenants(owner_id,name,phone,room,plan,price,due_date,paid) VALUES(?,?,?,?,?,?,?,?)",(o['id'],request.form['name'],request.form['phone'],request.form['room'],request.form['plan'],request.form['price'],request.form['due'],1 if 'paid' in request.form else 0)); d.commit(); return redirect('/tenants')
    ts=d.execute("SELECT * FROM tenants WHERE owner_id=?",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{t['name']}</td><td>{t['phone']}</td><td>{t['room']}</td><td>{t['price']:,}</td><td>{t['due_date']}</td><td>{'Paid' if t['paid'] else 'NOT PAID'}</td><td><a href='/tenant/pay/{t['id']}'>Mark Paid</a> <a href='/tenant/block/{t['id']}'>Block</a></td></tr>" for t in ts])
    return render(f"<div class='box'><h2>Tenants</h2><form method='post'><input name='name' required placeholder='Name'><input name='phone' required placeholder='Phone'><input name='room' required placeholder='Room'><select name='plan'><option>Monthly</option><option>Weekly</option></select><input name='price' required placeholder='Price'><input type='date' name='due' required><label><input type='checkbox' name='paid' style='width:auto'> Paid</label><button class='btn'>Add</button></form><table><tr><th>Name</th><th>Phone</th><th>Room</th><th>Rent</th><th>Due</th><th>Status</th><th></th></tr>{rows}</table></div>",o)
@app.route('/tenant/<action>/<int:id>')
def tenant_action(action,id):
    o=need(); d=db(); d.execute("UPDATE tenants SET paid=?,status=? WHERE id=? AND owner_id=?",(1 if action=='pay' else 0,'active' if action=='pay' else 'blocked',id,o['id'])); d.commit(); return redirect('/tenants')
@app.route('/monitor')
def monitor():
    o=need()
    if not o: return redirect('/login')
    ss=db().execute("SELECT * FROM sessions WHERE owner_id=? AND online=1",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{x['voucher_code']}</td><td>{x['user_ip']}</td><td>{x['data_used_mb']} MB</td><td>{x['started']}</td><td><a href='/disconnect/{x['id']}'>Disconnect</a></td></tr>" for x in ss])
    return render(f"<div class='box'><h2>Live Monitor - Online {len(ss)}</h2><table><tr><th>Voucher</th><th>IP</th><th>Data</th><th>Started</th><th></th></tr>{rows}</table></div>",o)
@app.route('/disconnect/<int:id>')
def disc(id):
    o=need(); d=db()
    d.execute("UPDATE sessions SET online=0 WHERE id=?"+("" if is_super(o) else " AND owner_id=?"),(id,) if is_super(o) else (id,o['id'])); d.commit(); return redirect('/super/monitor' if is_super(o) else '/monitor')
@app.route('/transactions')
def trans():
    o=need()
    if not o: return redirect('/login')
    ts=db().execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 100",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td style='color:#FF0000'>{t['fee']:,}</td><td>{t['net']:,}</td></tr>" for t in ts])
    return render(f"<div class='box'><h2>Transactions</h2><table><tr><th>Date</th><th>Desc</th><th>Amount</th><th>Fee</th><th>You Get</th></tr>{rows}</table></div>",o)
@app.route('/fees')
def fees():
    o=need(); total=db().execute("SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?",(o['id'],)).fetchone()[0]; s=get_settings()
    return render(f"<div class='box'><h2>Fees Paid to RONCOM</h2><h1 style='color:#FF0000'>UGX {total:,}</h1><p>MoMo {s['momo_pct']}% Paper {s['paper_pct']}% Agent {s['agent_pct']}%</p></div>",o)
@app.route('/sales')
def sales(): return redirect('/dashboard')
@app.route('/sales/vouchers')
def sales_v(): return redirect('/vouchers')
@app.route('/sales/disbursements',methods=['GET','POST'])
def disbursements():
    o=need()
    if not o: return redirect('/login')
    d=db()
    if request.method=='POST': d.execute("INSERT INTO disbursements(owner_id,phone,payee,amount,method,status,created_at) VALUES(?,?,?,?,?,?,?)",(o['id'],request.form['phone'],request.form['payee'],request.form['amount'],request.form['method'],'PENDING',str(datetime.datetime.now()))); d.commit(); return redirect('/sales/disbursements')
    rows="".join([f"<tr><td>{x['payee']}</td><td>{x['phone']}</td><td>UGX {x['amount']:,}</td><td>{x['method']}</td><td>{x['status']}</td></tr>" for x in d.execute("SELECT * FROM disbursements WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Disbursements / Withdraw</h2><form method='post'><input name='phone' required placeholder='Phone'><input name='payee' required placeholder='Payee'><input name='amount' type='number' required><select name='method'><option>MTN</option><option>Airtel</option><option>Bank</option></select><button class='btn'>Request</button></form><table><tr><th>Payee</th><th>Phone</th><th>Amount</th><th>Method</th><th>Status</th></tr>{rows}</table></div>",o)
@app.route('/agent-pos',methods=['GET','POST'])
def agent_pos():
    o=need()
    if not o: return redirect('/login')
    d=db(); s=get_settings()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?",(request.form['package_id'],o['id'])).fetchone(); fee,_=calc_fee(pkg['price'],'Agent',s); code=secrets.token_hex(3).upper()
        d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",(o['id'],code,pkg['name'],pkg['price'],'Agent',fee,pkg['price']-fee,'unused',str(datetime.datetime.now())))
        d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],pkg['price'],fee,pkg['price']-fee,'Agent',f"Agent PoS {code}",str(datetime.datetime.now()))); d.commit()
        return render(f"<div class='box'><h2>Voucher Created</h2><h1 style='color:#FF0000'>{code}</h1><p>{pkg['name']} UGX {pkg['price']:,}</p><a class='btn' href='/agent-pos'>Sell Another</a></div>",o)
    opts="".join([f"<option value='{p['id']}'>{p['name']} UGX {p['price']:,}</option>" for p in d.execute("SELECT * FROM packages WHERE owner_id=?",(o['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Agent PoS</h2><form method='post'><select name='package_id'>{opts}</select><button class='btn'>Sell Voucher</button></form></div>",o)
@app.route('/float')
def float_bal():
    o=need(); tot=db().execute("SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?",(o['id'],)).fetchone()[0]; dis=db().execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?",(o['id'],)).fetchone()[0]
    return render(f"<div class='box'><h2>Float Balance</h2><h1>UGX {tot-dis:,}</h1><a class='btn' href='/float/topup'>Top Up</a> <a class='btn btn-grey' href='/float/history'>History</a></div>",o)
@app.route('/float/topup',methods=['GET','POST'])
def float_topup():
    o=need(); msg="Float topped up (demo)" if request.method=='POST' else ""
    return render(f"<div class='box'><h2>Top Up Float</h2><p>{msg}</p><form method='post'><input name='amount' type='number' required><select name='method'><option>MTN</option><option>Airtel</option><option>Bank</option></select><button class='btn'>Top Up</button></form></div>",o)
@app.route('/float/history')
def float_hist(): return redirect('/transactions')
@app.route('/analytics')
def analytics():
    o=need(); d=db(); cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?",(o['id'],)).fetchone()[0]; tot=d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=?",(o['id'],)).fetchone()[0]
    return render(f"<div class='x-card'><h3>Data Used</h3><h2>{round(cnt*1.8+12.5,1)} GB</h2></div><div class='x-card'><h3>Users/Vouchers</h3><h2>{cnt}</h2></div><div class='x-card'><h3>Revenue</h3><h2>UGX {tot:,}</h2></div><div class='x-card'><h3>Peak</h3><h2>7-9 PM</h2></div><div class='box'><h3>Device Split</h3><p>Phones 82% | Laptops 12% | Other 6%</p></div>",o)
@app.route('/router')
def router():
    o=need(); cnt=db().execute("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1",(o['id'],)).fetchone()[0]
    return render(f"<div class='x-card'><h3>Router</h3><h2 style='color:#00C853'>ONLINE</h2></div><div class='x-card'><h3>Connected</h3><h2>{cnt}</h2></div><div class='box'><h2>MikroTik 192.168.88.1</h2><a class='btn' href='/router/script'>Config Scripts</a></div>",o)
SCRIPTS={
"1 Hotspot Setup":"/interface bridge add name=bridge-hotspot\n/ip address add address=192.168.88.1/24 interface=bridge-hotspot\n/ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200\n/ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no\n/ip hotspot profile add name=roncom-profile hotspot-address=192.168.88.1 login-by=http-chap,http-pap html-directory=hotspot\n/ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no\n/ip hotspot user profile add name=DAILY session-timeout=1d rate-limit=10M/10M shared-users=1\n/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade",
"2 Auto-Fix":":do { /ip hotspot set [find name=roncom-hotspot] disabled=no } on-error={}\n/ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes\n:put \"RONCOM AUTO-FIX DONE\"",
"3 PPPoE":"/ip pool add name=pppoe-pool ranges=10.10.10.10-10.10.10.200\n/ppp profile add name=roncom-pppoe local-address=10.10.10.1 remote-address=pppoe-pool rate-limit=10M/10M\n/interface pppoe-server server add service-name=roncom-pppoe interface=ether2 default-profile=roncom-pppoe disabled=no",
"4 Load Balance PCC":"/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=WAN1_conn\n/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=WAN2_conn",
"5 Ruijie VLANs":"VLAN10 Mgmt 192.168.10.0/24, VLAN20 Hotspot 192.168.88.0/24, VLAN30 PPPoE 10.10.10.0/24, VLAN40 Guest 192.168.40.0/24\nSSID RONCOM WiFi = VLAN20",
"6 Omada":"Adopt ER605+EAPs, Networks VLAN10/20/30/40 as above, SSID RONCOM WiFi VLAN20, Load Balance WAN1/WAN2 50/50"}
@app.route('/router/script')
def router_script():
    o=need(); body=""
    for i,(k,v) in enumerate(SCRIPTS.items()): body+=f"<div class='box'><h3>{k}</h3><button class='btn' onclick=\"copyScript('s{i}','m{i}')\">Copy</button> <span id='m{i}'></span><pre id='s{i}'>{v}</pre></div>"
    return render(body,o)
@app.route('/support',methods=['GET','POST'])
def support():
    o=need(); d=db()
    if request.method=='POST': d.execute("INSERT INTO tickets(owner_id,subject,customer,priority,created) VALUES(?,?,?,?,?)",(o['id'],request.form['subject'],request.form['name'],request.form['priority'],str(datetime.datetime.now()))); d.commit(); return redirect('/support')
    rows="".join([f"<tr><td>#T-{1000+t['id']}</td><td>{t['subject']}</td><td>{t['customer']}</td><td>{t['priority']}</td><td>{t['status']}</td></tr>" for t in d.execute("SELECT * FROM tickets WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Support Tickets</h2><form method='post'><input name='name' required placeholder='Customer'><input name='subject' required placeholder='Subject'><select name='priority'><option>Low</option><option>Medium</option><option>High</option></select><textarea name='message'></textarea><button class='btn'>New Ticket</button></form><table><tr><th>ID</th><th>Subject</th><th>Customer</th><th>Priority</th><th>Status</th></tr>{rows}</table></div>",o)
@app.route('/remote',methods=['GET','POST'])
def remote():
    o=need(); msg="Device added" if request.method=='POST' else ""
    return render(f"<div class='box'><h2>Remote Access</h2><p>{msg}</p><input value='https://roncom-{o['id']}-wifi.onrender.com' readonly><form method='post'><input name='device' required placeholder='Device name'><button class='btn'>Add Device</button></form></div>",o)
@app.route('/users/<page>')
def users(page):
    o=need(); body={"staff":f"<table><tr><th>Name</th><th>Role</th></tr><tr><td>{o['name']}</td><td>Owner</td></tr></table>","customers":"Customers appear after voucher purchases.","roles":"Owner: full | Agent: sell only | Staff: view sales"}.get(page,"")
    return render(f"<div class='box'><h2>{page.title()}</h2>{body}</div>",o)
@app.route('/account')
def account(): return redirect('/settings')
# Settings (generic saver)
@app.route('/settings',methods=['GET','POST'])
def settings_profile():
    o=need()
    if request.method=='POST':
        d=db(); pw=request.form.get('password')
        if pw: d.execute("UPDATE owners SET name=?,email=?,password=? WHERE id=?",(request.form['name'],request.form['email'],h(pw),o['id']))
        else: d.execute("UPDATE owners SET name=?,email=? WHERE id=?",(request.form['name'],request.form['email'],o['id']))
        d.commit(); o=me()
    return render(f"<div class='box'><h2>Profile</h2><form method='post'><input name='name' value='{o['name']}'><input name='email' value='{o['email']}'><input name='password' type='password' placeholder='New password (blank=keep)'><button class='btn'>Save</button></form></div>",o)
@app.route('/settings/<page>',methods=['GET','POST'])
def settings_page(page):
    o=need()
    if page=='captive':
        if request.method=='POST':
            for k in ['wa','support','momo']: setkv(k,request.form.get(k,''))
        wa,support,momo=kv('wa','256700000000'),kv('support','0706859041'),kv('momo','+256700000000')
        tpl=f"RONCOM WiFi login.html - WhatsApp {wa} Support {support} MoMo {momo}\nPackages: Daily 1000 https://wa.me/{wa}?text=DAILY | Weekly 6000 | Monthly 30000 | 3-Hours 500"
        return render(f"<div class='box'><h2>Captive Portal Numbers</h2><form method='post'><label>WhatsApp</label><input name='wa' value='{wa}'><label>Support</label><input name='support' value='{support}'><label>MoMo</label><input name='momo' value='{momo}'><button class='btn'>Save</button></form><pre id='cap'>{tpl}</pre><button class='btn' onclick=\"copyScript('cap','cm')\">Copy login.html info</button><span id='cm'></span></div>",o)
    fields={'general':['Business Name','SSID','Timezone Africa/Kampala','Currency UGX'],'wifi':['Hotspot SSID','Welcome Message'],'routers':['Router Name','Router IP 192.168.88.1','Type MikroTik/Ruijie/Omada'],'sms':['Provider','API Key','Sender ID RONCOM','Template'],'payments':['MTN Number','Airtel Number'],'gateways':['MTN API Key','Airtel API Key','Flutterwave Key'],'advanced':['Agent Commission %','Auto Disconnect Yes/No']}.get(page,['Setting'])
    if request.method=='POST':
        for i,f in enumerate(fields): setkv(f"{o['id']}:{page}:{i}",request.form.get(f'f{i}',''))
    inputs="".join([f"<label>{f}</label><input name='f{i}' value='{kv(str(o['id'])+':'+page+':'+str(i))}'>" for i,f in enumerate(fields)])
    return render(f"<div class='box'><h2>{page.title()} Settings</h2><form method='post'>{inputs}<button class='btn'>Save</button></form></div>",o)
# Super extras
@app.route('/super')
def super_admin(): return redirect('/super-dashboard')
@app.route('/super/view/<int:id>')
def super_view(id):
    o=need()
    if not is_super(o): return redirect('/dashboard')
    ow=db().execute("SELECT * FROM owners WHERE id=?",(id,)).fetchone()
    return render(f"<div class='box'><h2>{ow['name']} - {ow['wifi_name']}</h2><p>{ow['email']} {ow['phone']} {ow['status']}</p><a class='btn' href='/super/suspend/{id}'>Suspend</a> <a class='btn btn-green' href='/super/activate/{id}'>Activate</a> <a class='btn btn-black' href='/super/reset/{id}'>Reset 1234</a> <a class='btn' href='/super/delete/{id}'>Delete</a></div>",o)
@app.route('/super/<action>/<int:id>')
def super_action(action,id):
    if not is_super(me()): return redirect('/dashboard')
    d=db()
    if action=='delete':
        for t in ["vouchers","tenants","sessions","packages","transactions","disbursements","tickets"]: d.execute(f"DELETE FROM {t} WHERE owner_id=?",(id,))
        d.execute("DELETE FROM owners WHERE id=?",(id,)); d.commit(); return redirect('/super-dashboard')
    if action in ('suspend','activate'): d.execute("UPDATE owners SET status=? WHERE id=?",('suspended' if action=='suspend' else 'active',id))
    if action=='reset': d.execute("UPDATE owners SET password=? WHERE id=?",(h('1234'),id))
    d.commit(); return redirect(f'/super/view/{id}')
@app.route('/super/vouchers')
def super_vouchers():
    o=need()
    if not is_super(o): return redirect('/dashboard')
    q=request.args.get('q',''); vs=db().execute("SELECT v.*,ow.wifi_name FROM vouchers v JOIN owners ow ON v.owner_id=ow.id WHERE v.code LIKE ? OR ow.wifi_name LIKE ? ORDER BY v.id DESC LIMIT 200",(f'%{q}%',f'%{q}%')).fetchall()
    rows="".join([f"<tr><td>{v['code']}</td><td>{v['wifi_name']}</td><td>{v['package']}</td><td>{v['price']:,}</td><td style='color:#FF0000'>{v['fee']:,}</td><td>{v['status']}</td></tr>" for v in vs])
    return render(f"<div class='box'><h2>All Vouchers</h2><form><input name='q' value='{q}' placeholder='Search'><button class='btn'>Search</button></form><table><tr><th>Code</th><th>WiFi</th><th>Package</th><th>Price</th><th>Fee</th><th>Status</th></tr>{rows}</table></div>",o)
@app.route('/super/monitor')
def super_monitor():
    o=need()
    if not is_super(o): return redirect('/dashboard')
    ss=db().execute("SELECT s.*,ow.wifi_name FROM sessions s JOIN owners ow ON s.owner_id=ow.id WHERE s.online=1").fetchall()
    rows="".join([f"<tr><td>{x['wifi_name']}</td><td>{x['voucher_code']}</td><td>{x['user_ip']}</td><td><a href='/disconnect/{x['id']}'>Disconnect</a></td></tr>" for x in ss])
    return render(f"<div class='box'><h2>All Online {len(ss)}</h2><table>{rows}</table></div>",o)
@app.route('/super/fees')
def super_fees():
    o=need()
    if not is_super(o): return redirect('/dashboard')
    date=request.args.get('date',''); ts=db().execute("SELECT t.*,ow.wifi_name FROM transactions t JOIN owners ow ON t.owner_id=ow.id WHERE t.created LIKE ? ORDER BY t.id DESC LIMIT 200",(date+'%',)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['wifi_name']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td style='color:#FF0000'>{t['fee']:,}</td></tr>" for t in ts])
    return render(f"<div class='box'><h2>Fee Report Total UGX {sum(t['fee'] for t in ts):,}</h2><form><input type='date' name='date' value='{date}'><button class='btn'>Filter</button></form><table>{rows}</table></div>",o)
@app.route('/super/settings',methods=['GET','POST'])
def super_settings():
    o=need()
    if not is_super(o): return redirect('/dashboard')
    if request.method=='POST': db().execute("UPDATE settings SET momo_pct=?,paper_pct=?,agent_pct=?,sms_fee=? WHERE id=1",(request.form['momo_pct'],request.form['paper_pct'],request.form['agent_pct'],request.form['sms_fee'])); db().commit()
    s=get_settings(); return render(f"<div class='box'><h2>RONCOM Rates</h2><form method='post'><label>MoMo %</label><input name='momo_pct' type='number' value='{s['momo_pct']}'><label>Paper %</label><input name='paper_pct' type='number' value='{s['paper_pct']}'><label>Agent %</label><input name='agent_pct' type='number' value='{s['agent_pct']}'><label>SMS Fee</label><input name='sms_fee' type='number' value='{s['sms_fee']}'><button class='btn'>Save</button></form></div>",o)
@app.route('/connect')
def connect(): return redirect('/portal')
if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)))
