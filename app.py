# ============================================================
# RONCOM BILLING SYSTEM - FULL COMPLETE
# Super Admin + Reseller + Captive Portal + Packages + Vouchers Bulk/Print
# Super: roncom256@gmail.com / roncom123
# ============================================================
import sqlite3, secrets, hashlib, datetime, os
from flask import Flask, request, redirect, session, g, render_template_string, abort
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "roncom-secret-2026")
DB = os.environ.get("DB", "roncom.db")
SUPER_EMAIL = "roncom256@gmail.com"
BRAND = "#FF0000"  # RONCOM Red - LOCKED

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close(e):
    d = g.pop('db', None)
    if d: d.close()
def h(p): return hashlib.sha256(p.encode()).hexdigest()
def now(): return str(datetime.datetime.now())[:19]
def today(): return str(datetime.date.today())

def init():
    d = sqlite3.connect(DB); c = d.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS settings(id INTEGER PRIMARY KEY,momo_pct INT DEFAULT 10,paper_pct INT DEFAULT 3,agent_pct INT DEFAULT 3,sms_fee INT DEFAULT 35,site_name TEXT DEFAULT 'RONCOM');
    CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,phone TEXT UNIQUE,wifi_name TEXT,location TEXT,password TEXT,role TEXT DEFAULT 'reseller',status TEXT DEFAULT 'active',float_bal INT DEFAULT 0,created TEXT);
    CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY,owner_id INT,name TEXT,price INT,duration TEXT,speed TEXT DEFAULT '10M/10M',type TEXT DEFAULT 'hotspot');
    CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY,owner_id INT,code TEXT UNIQUE,package TEXT,price INT,type TEXT,fee INT,owner_gets INT,status TEXT DEFAULT 'unused',created TEXT,used_at TEXT);
    CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,owner_id INT,name TEXT,phone TEXT,username TEXT,password TEXT,plan TEXT,price INT,due_date TEXT,paid INT DEFAULT 0,status TEXT DEFAULT 'active',type TEXT DEFAULT 'pppoe');
    CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,owner_id INT,voucher_code TEXT,username TEXT,user_ip TEXT,mac TEXT,data_mb INT DEFAULT 0,online INT DEFAULT 1,started TEXT);
    CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY,owner_id INT,amount INT,fee INT,net INT,type TEXT,description TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS payouts(id INTEGER PRIMARY KEY,owner_id INT,phone TEXT,payee TEXT,amount INT,method TEXT,status TEXT DEFAULT 'PENDING',created TEXT);
    CREATE TABLE IF NOT EXISTS routers(id INTEGER PRIMARY KEY,owner_id INT,name TEXT,ip TEXT,type TEXT,status TEXT DEFAULT 'online',created TEXT);
    CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY,owner_id INT,subject TEXT,customer TEXT,priority TEXT,status TEXT DEFAULT 'OPEN',message TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS staff(id INTEGER PRIMARY KEY,owner_id INT,name TEXT,email TEXT,role TEXT,status TEXT DEFAULT 'active');
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor TEXT,action TEXT,created TEXT);
    """)
    if not c.execute("SELECT * FROM settings WHERE id=1").fetchone():
        c.execute("INSERT INTO settings VALUES(1,10,3,3,35,'RONCOM')")
    if not c.execute("SELECT * FROM users WHERE email=?", (SUPER_EMAIL,)).fetchone():
        c.execute("INSERT INTO users(name,email,phone,wifi_name,location,password,role,created) VALUES(?,?,?,?,?,?,?,?)",
                  ("RONCOM Super Admin", SUPER_EMAIL, "0700000000", "RONCOM", "Kampala", h("roncom123"), "super", today()))
        oid = c.execute("SELECT id FROM users WHERE email=?", (SUPER_EMAIL,)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            c.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
    d.commit(); d.close()
init()
def settings():
    d=sqlite3.connect(DB); d.row_factory=sqlite3.Row
    s=d.execute("SELECT * FROM settings WHERE id=1").fetchone(); d.close(); return s
def me():
    return db().execute("SELECT * FROM users WHERE id=?",(session['uid'],)).fetchone() if 'uid' in session else None
def is_super(u): return bool(u and u['role']=='super')
def fee_calc(price,typ,s):
    pct = s['momo_pct'] if typ=='Mobile Money' else s['agent_pct'] if typ=='Agent' else s['paper_pct']
    return round(price*pct/100), pct
def audit(actor,action):
    try: db().execute("INSERT INTO audit(actor,action,created) VALUES(?,?,?)",(actor,action,now())); db().commit()
    except: pass
def kv(k,default=""):
    r=db().execute("SELECT value FROM kv WHERE key=?",(k,)).fetchone(); return r[0] if r else default
def setkv(k,v): db().execute("INSERT OR REPLACE INTO kv VALUES(?,?)",(k,v)); db().commit()

BASE = """<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>RONCOM Billing</title><style>
*{box-sizing:border-box}body{font-family:Arial;margin:0;background:#F6F7FB;color:#111}
.top{background:#fff;padding:14px 20px;display:flex;justify-content:space-between;position:sticky;top:0;z-index:9;box-shadow:0 2px 10px rgba(0,0,0,.06)}
.logo{font-size:26px;font-weight:900;color:"""+BRAND+"""} .logo span{color:#111}.top a{color:"""+BRAND+""";font-weight:800;text-decoration:none;font-size:13px}
.side{width:245px;background:#1A0000;position:fixed;top:57px;bottom:0;padding:14px;overflow-y:auto}
.side a{color:#FFD6D6;display:block;padding:10px 12px;text-decoration:none;border-radius:10px;margin:3px 0;font-size:14px;font-weight:600}
.side a:hover{background:"""+BRAND+""";color:#fff}.sec{color:#FF8080;font-size:11px;font-weight:900;letter-spacing:1.4px;margin:16px 8px 5px}
.main{margin-left:245px;padding:20px}.box{background:#fff;padding:20px;border-radius:16px;margin:12px 0;box-shadow:0 2px 10px rgba(0,0,0,.05)}
.card{background:#fff;padding:18px;border-radius:16px;display:inline-block;min-width:205px;margin:6px;border-left:5px solid """+BRAND+""";vertical-align:top;box-shadow:0 2px 10px rgba(0,0,0,.05)}
.card h3{margin:0;font-size:12px;color:#64748B;text-transform:uppercase}.card h2{margin:8px 0;font-size:26px}.card p{margin:0;color:#64748B;font-size:13px}
.btn{background:"""+BRAND+""";color:#fff;padding:11px 17px;border:none;border-radius:11px;text-decoration:none;display:inline-block;font-weight:800;cursor:pointer}
.btn-dark{background:#111}.btn-green{background:#00A651}.btn-light{background:#FFE5E5;color:#111}.btn-red{background:#E11D48}
input,select,textarea{width:100%;padding:11px;border:2px solid #E5E7EB;border-radius:11px;margin:6px 0}label{font-size:13px;font-weight:800}
table{width:100%;border-collapse:collapse}th{background:"""+BRAND+""";color:#fff;padding:11px;text-align:left;font-size:13px}td{padding:10px;border-bottom:1px solid #EEF0F5;font-size:14px}
.badge{padding:4px 10px;border-radius:20px;font-size:12px;font-weight:800;background:#DCFCE7}.badge.red{background:#FFE4E6;color:#E11D48}.badge.yellow{background:#FEF3C7}
pre{background:#111;color:#eee;padding:14px;border-radius:10px;overflow:auto;max-height:340px;font-size:12px;white-space:pre-wrap}
.chart{display:flex;align-items:flex-end;gap:12px;height:140px}.bar{flex:1;background:"""+BRAND+""";border-radius:8px 8px 0 0;min-height:8px;position:relative}
.bar span{position:absolute;top:-22px;left:50%;transform:translateX(-50%);font-size:11px;font-weight:800}
.labels{display:flex;gap:12px}.labels div{flex:1;text-align:center;font-size:11px;color:#64748B}
@media(max-width:760px){.side{position:relative;width:100%;top:0}.main{margin-left:0}}
</style><script>function cp(id,m){navigator.clipboard.writeText(document.getElementById(id).innerText);document.getElementById(m).innerText='Copied!'}</script></head>
<body><div class='top'><div class='logo'>RON<span>COM</span></div><div><a href='/'>Home</a> &nbsp;<a href='/portal'>Customer Portal</a> &nbsp;<a href='/hotspot'>Hotspot Login</a> &nbsp;<a href='/dashboard'>Dashboard</a></div></div>
<div class='side'>
{% if super %}
<div class='sec'>SUPER ADMIN</div>
<a href='/super'>Overview</a><a href='/super/resellers'>WiFi Resellers</a><a href='/super/vouchers'>All Vouchers</a>
<a href='/super/transactions'>All Transactions</a><a href='/super/revenue'>Revenue & Fees</a><a href='/super/payouts'>Payouts</a>
<a href='/super/routers'>Routers / NAS</a><a href='/super/online'>Online Users</a><a href='/super/packages'>Package Templates</a>
<a href='/super/support'>Support Tickets</a><a href='/super/sms'>SMS Settings</a><a href='/super/gateways'>Payment Gateways</a>
<a href='/super/reports'>Reports</a><a href='/super/audit'>Audit Logs</a><a href='/super/settings'>System Settings</a>
{% endif %}
<div class='sec'>RESELLER</div>
<a href='/reseller'>Dashboard</a><a href='/vouchers'>Vouchers</a><a href='/vouchers/bulk'>Bulk Vouchers</a><a href='/vouchers/print'>Print Vouchers</a><a href='/agent-pos'>Agent PoS</a><a href='/packages'>Packages</a>
<a href='/customers'>PPPoE Customers</a><a href='/monitor'>Live Monitor</a><a href='/router'>Router</a><a href='/router/script'>MikroTik Scripts</a>
<div class='sec'>MONEY</div>
<a href='/sales'>Sales</a><a href='/transactions'>Transactions</a><a href='/wallet'>Wallet / Float</a><a href='/payouts'>Withdraw / Payouts</a><a href='/fees'>My Fees</a>
<div class='sec'>MANAGE</div>
<a href='/staff'>Staff & Roles</a><a href='/analytics'>Analytics</a><a href='/support'>Support</a><a href='/captive'>Captive Portal</a>
<a href='/remote'>Remote Access</a><a href='/settings'>Settings</a>
<div class='sec'>ACCOUNT</div><a href='/logout'>Logout</a>
</div><div class='main'>{{content|safe}}</div></body></html>"""
def render(c,u=None): return render_template_string(BASE,content=c,super=is_super(u))
def guard(super_only=False):
    u=me()
    if not u: return None, redirect('/login')
    if super_only and not is_super(u): return None, redirect('/reseller')
    return u, None
def cards(items):
    return "".join([f"<div class='card'><h3>{t}</h3><h2>{v}</h2><p>{s}</p></div>" for t,v,s in items])
def chart(oid,super_flag):
    d=db(); days=[]
    for i in range(6,-1,-1):
        ds=str(datetime.date.today()-datetime.timedelta(days=i))
        amt=(d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE created LIKE ?",(ds+'%',)) if super_flag
             else d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=? AND created LIKE ?",(oid,ds+'%'))).fetchone()[0]
        days.append((ds[5:],amt))
    m=max([x[1] for x in days]+[1]) or 1
    bars="".join([f"<div class='bar' style='height:{int(x[1]/m*110)+8}px'><span>{x[1]:,}</span></div>" for x in days])
    labels="".join([f"<div>{x[0]}</div>" for x in days])
    return f"<div class='box'><h3>Sales Last 7 Days</h3><div class='chart'>{bars}</div><div class='labels'>{labels}</div></div>"
def auth(title,fields,btn,foot,err=""):
    return f"""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>
body{{font-family:Arial;margin:0;background:#1A0000;color:#fff}}.logo{{padding:20px;font-size:32px;font-weight:900;color:{BRAND}}}.logo span{{color:#fff}}
.wrap{{max-width:430px;margin:10px auto;padding:0 20px}}label{{display:block;font-weight:700;margin:14px 0 6px}}
input{{width:100%;padding:13px;border-radius:9px;border:none;background:#2B0000;color:#fff;box-sizing:border-box}}
.btn{{width:100%;background:{BRAND};color:#fff;border:none;padding:15px;border-radius:9px;font-weight:900;margin-top:20px}}
.err{{background:#E11D48;padding:12px;border-radius:9px;text-align:center}}a{{color:#FF8080}}</style></head>
<body><div class='logo'>RON<span>COM</span></div><div class='wrap'><h1 style='text-align:center'>{title}</h1>
{('<div class=err>'+err+'</div>') if err else ''}<form method='post'>{fields}<button class='btn'>{btn}</button></form>{foot}</div></body></html>"""

@app.route('/')
def home():
    s=settings()
    return render(f"<div class='box'><h1 style='color:{BRAND}'>RONCOM WiFi Billing</h1><p>Hotspot + PPPoE billing for resellers. MoMo {s['momo_pct']}% | Paper {s['paper_pct']}% | Agent {s['agent_pct']}%</p><a class='btn' href='/register'>Become a Reseller</a> <a class='btn btn-dark' href='/login'>Login</a> <a class='btn btn-light' href='/portal'>Buy WiFi</a> <a class='btn btn-dark' href='/hotspot'>Hotspot Login</a></div>",me())
@app.route('/register',methods=['GET','POST'])
def register():
    flds="".join([f"<label>{l}</label><input name='{n}' type='{t}' required placeholder='{p}'>" for l,n,t,p in [("Email","email","email","you@email.com"),("Full Name","name","text","John Doe"),("Phone","phone","text","0771234567"),("WiFi Name","wifi_name","text","JOHN-WIFI"),("Location","location","text","Kampala"),("Password","password","password","")]])
    if request.method=='POST':
        f=request.form; email=f['email'].strip().lower()
        if email==SUPER_EMAIL or db().execute("SELECT * FROM users WHERE email=? OR phone=?",(email,f['phone'])).fetchone():
            return auth("Create Reseller Account",flds,"Create Account","<p><a href='/login'>Login</a></p>","Email/phone already registered or reserved")
        d=db(); d.execute("INSERT INTO users(name,email,phone,wifi_name,location,password,role,created) VALUES(?,?,?,?,?,?,?,?)",(f['name'],email,f['phone'],f['wifi_name'],f['location'],h(f['password']),'reseller',today())); d.commit()
        oid=d.execute("SELECT id FROM users WHERE email=?",(email,)).fetchone()[0]
        for n,p,dur in [("3 Hours",500,"3h"),("Daily",1500,"24h"),("Weekly",6000,"7d"),("Monthly",20000,"30d")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit(); session['uid']=oid; audit(email,"reseller registered"); return redirect('/reseller')
    return auth("Create Reseller Account",flds,"Create Account","<p>Already have account? <a href='/login'>Login</a></p>")
@app.route('/login',methods=['GET','POST'])
def login():
    flds="<label>Email</label><input name='email' required><label>Password</label><input name='password' type='password' required>"
    if request.method=='POST':
        u=request.form['email'].strip().lower()
        o=db().execute("SELECT * FROM users WHERE (email=? OR phone=?) AND password=?",(u,u,h(request.form['password']))).fetchone()
        if o and o['status']=='active':
            session['uid']=o['id']; return redirect('/super' if is_super(o) else '/reseller')
        return auth("Welcome to RONCOM",flds,"Login","<p><a href='/register'>Create account</a></p>","Wrong login or suspended")
    return auth("Welcome to RONCOM",flds,"Login","<p>No account? <a href='/register'>Create</a> | <a href='/portal'>Buy WiFi</a></p>")
@app.route('/logout')
def logout(): session.clear(); return redirect('/')
@app.route('/dashboard')
def dashboard():
    u=me(); return redirect('/login' if not u else '/super' if is_super(u) else '/reseller')

@app.route('/portal')
def portal():
    d=db(); owner=d.execute("SELECT * FROM users WHERE wifi_name=?",(request.args.get('wifi',''),)).fetchone() or d.execute("SELECT * FROM users WHERE email=?",(SUPER_EMAIL,)).fetchone()
    session['portal_owner']=owner['id']
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?",(owner['id'],)).fetchall()
    cards_html="".join([f"<div style='display:flex;justify-content:space-between;border:2px solid #FFE5E5;padding:14px;border-radius:12px;margin:8px 0'><b>{p['name']}<br><small>{p['duration']} {p['speed']}</small></b><b style='color:{BRAND}'>UGX {p['price']:,}</b></div>" for p in pkgs])
    opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']:,}</option>" for p in pkgs])
    return f"""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#FFF0F0;margin:0}}.h{{background:{BRAND};color:#fff;padding:28px;text-align:center}}.w{{max-width:520px;margin:auto;padding:16px}}.card{{background:#fff;padding:18px;border-radius:16px;margin:12px 0}}input,select{{width:100%;padding:12px;margin:6px 0;box-sizing:border-box}}.btn{{background:{BRAND};color:#fff;width:100%;padding:14px;border:none;border-radius:12px;font-weight:900}}</style></head><body><div class='h'><h1>{owner['wifi_name']} WiFi</h1><p>Powered by RONCOM</p></div><div class='w'><div class='card'><h3>Choose Package</h3>{cards_html}</div><div class='card'><form method='post' action='/portal/connect'><label>Voucher Code</label><input name='code' required><button class='btn'>CONNECT</button></form><hr><form method='post' action='/portal/pay'><select name='pkg_id'>{opts}</select><input name='phone' placeholder='MoMo number' required><select name='network'><option>MTN MoMo</option><option>Airtel Money</option></select><button class='btn' style='background:#111'>PAY WITH MoMo</button></form></div><div class='card'>Help: {owner['phone']} | {owner['location']}</div></div></body></html>"""
@app.route('/portal/connect',methods=['POST'])
def portal_connect():
    code=request.form['code'].strip().upper(); d=db()
    v=d.execute("SELECT * FROM vouchers WHERE code=?",(code,)).fetchone()
    if not v or v['status']=='used': return f"<h2 style='font-family:Arial;color:red'>Invalid/used voucher</h2><a href='/portal'>Back</a>"
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,now()))
    d.execute("UPDATE vouchers SET status='used',used_at=? WHERE code=?",(now(),code)); d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px'><h1 style='color:green'>Connected!</h1><p>{code} {v['package']}</p></div>"
@app.route('/portal/pay',methods=['POST'])
def portal_pay():
    d=db(); oid=session.get('portal_owner')
    pkg=d.execute("SELECT * FROM packages WHERE id=?",(request.form.get('pkg_id'),)).fetchone()
    s=settings(); fee,_=fee_calc(pkg['price'],'Mobile Money',s); code=secrets.token_hex(3).upper()
    d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,created) VALUES(?,?,?,?,?,?,?,?)",(oid,code,pkg['name'],pkg['price'],'Mobile Money',fee,pkg['price']-fee,now()))
    d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(oid,pkg['price'],fee,pkg['price']-fee,'Mobile Money',f"MoMo {code} {request.form.get('phone')}",now())); d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px'><h2>MoMo Demo UGX {pkg['price']:,}</h2><h1 style='color:{BRAND}'>{code}</h1><form method='post' action='/portal/connect'><input name='code' value='{code}'><button>CONNECT</button></form></div>"

# SUPER
@app.route('/super')
def super_home():
    u,r=guard(True)
    if r: return r
    d=db(); s=settings(); tot=lambda q: d.execute(q).fetchone()[0]
    recent=d.execute("SELECT t.*,u.wifi_name FROM transactions t JOIN users u ON t.owner_id=u.id ORDER BY t.id DESC LIMIT 8").fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['wifi_name']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td style='color:{BRAND}'><b>{t['fee']:,}</b></td></tr>" for t in recent])
    return render(f"<h2>Super Admin Overview</h2><p>RONCOM rates MoMo {s['momo_pct']}% Paper {s['paper_pct']}% Agent {s['agent_pct']}%</p>"+cards([("Today Sales",f"UGX {d.execute('SELECT COALESCE(SUM(amount),0) FROM transactions WHERE created LIKE ?',(today()+'%',)).fetchone()[0]:,}","all resellers"),("Fees Earned",f"UGX {tot('SELECT COALESCE(SUM(fee),0) FROM transactions'):,}",f"sales UGX {tot('SELECT COALESCE(SUM(amount),0) FROM transactions'):,}"),("Resellers",tot("SELECT COUNT(*) FROM users WHERE role='reseller'"),"wifi owners"),("Online Now",tot("SELECT COUNT(*) FROM sessions WHERE online=1"),f"vouchers {tot('SELECT COUNT(*) FROM vouchers')}"),("Pending Payouts",tot("SELECT COUNT(*) FROM payouts WHERE status='PENDING'"),"need approval"),("Open Tickets",tot("SELECT COUNT(*) FROM tickets WHERE status='OPEN'"),"support")])+chart(u['id'],True)+f"<div class='box'><h3>Recent Transactions</h3><table><tr><th>Date</th><th>WiFi</th><th>Description</th><th>Amount</th><th>Your Fee</th></tr>{rows}</table></div>",u)
@app.route('/super/resellers')
def super_resellers():
    u,r=guard(True)
    if r: return r
    q=request.args.get('q',''); rows_data=db().execute("SELECT * FROM users WHERE role='reseller' AND (name LIKE ? OR wifi_name LIKE ? OR email LIKE ?) ORDER BY id DESC",(f'%{q}%',)*3).fetchall()
    rows=""
    for x in rows_data:
        fees=db().execute("SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?",(x['id'],)).fetchone()[0]
        rows+=f"<tr><td><b>{x['name']}</b><br>{x['email']}</td><td>{x['wifi_name']}<br>{x['location']}</td><td>{x['phone']}</td><td>UGX {fees:,}</td><td><span class='badge {'red' if x['status']!='active' else ''}'>{x['status']}</span></td><td><a class='btn' href='/super/reseller/{x['id']}'>View</a></td></tr>"
    return render(f"<div class='box'><h2>WiFi Resellers ({len(rows_data)})</h2><form><input name='q' value='{q}' placeholder='Search name/wifi/email'><button class='btn'>Search</button></form><table><tr><th>Reseller</th><th>WiFi</th><th>Phone</th><th>Fees Paid</th><th>Status</th><th></th></tr>{rows}</table></div>",u)
@app.route('/super/reseller/<int:id>')
def super_reseller(id):
    u,r=guard(True)
    if r: return r
    d=db(); x=d.execute("SELECT * FROM users WHERE id=?",(id,)).fetchone()
    if not x: abort(404)
    q=lambda sql: d.execute(sql,(id,)).fetchone()[0]
    return render(f"<div class='box'><h2>{x['name']} - {x['wifi_name']}</h2><p>{x['email']} | {x['phone']} | {x['location']} | {x['status']}</p>"+cards([("Vouchers",q("SELECT COUNT(*) FROM vouchers WHERE owner_id=?"),""),("Your Fees",f"UGX {q('SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?'):,}",''),("Their Revenue",f"UGX {q('SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?'):,}",''),("Online",q("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1"),'')])+f"<br><a class='btn btn-red' href='/super/reseller/{id}/suspend'>Suspend</a> <a class='btn btn-green' href='/super/reseller/{id}/activate'>Activate</a> <a class='btn btn-dark' href='/super/reseller/{id}/reset'>Reset Password 1234</a> <a class='btn btn-red' href='/super/reseller/{id}/delete'>Delete</a></div>",u)
@app.route('/super/reseller/<int:id>/<action>')
def super_reseller_action(id,action):
    u,r=guard(True)
    if r: return r
    d=db()
    if action=='delete':
        for t in ["vouchers","customers","sessions","packages","transactions","payouts","routers","tickets","staff"]:
            d.execute(f"DELETE FROM {t} WHERE owner_id=?",(id,))
        d.execute("DELETE FROM users WHERE id=?",(id,)); d.commit(); audit(u['email'],f"deleted reseller {id}"); return redirect('/super/resellers')
    if action in ('suspend','activate'): d.execute("UPDATE users SET status=? WHERE id=?",('suspended' if action=='suspend' else 'active',id))
    if action=='reset': d.execute("UPDATE users SET password=? WHERE id=?",(h('1234'),id))
    d.commit(); audit(u['email'],f"{action} reseller {id}"); return redirect(f'/super/reseller/{id}')
def super_table(title,sql,cols,params=()):
    u,r=guard(True)
    if r: return r
    rows_data=db().execute(sql,params).fetchall()
    rows="".join(["<tr>"+"".join([f"<td>{x[c]}</td>" for c in cols])+"</tr>" for x in rows_data])
    return render(f"<div class='box'><h2>{title}</h2><table><tr>{''.join([f'<th>{c}</th>' for c in cols])}</tr>{rows}</table></div>",u)
@app.route('/super/vouchers')
def super_vouchers(): return super_table("All Vouchers","SELECT v.code,u.wifi_name,v.package,v.price,v.type,v.fee,v.status,v.created FROM vouchers v JOIN users u ON v.owner_id=u.id ORDER BY v.id DESC LIMIT 200",["code","wifi_name","package","price","type","fee","status","created"])
@app.route('/super/transactions')
def super_tx(): return super_table("All Transactions","SELECT t.created,u.wifi_name,t.description,t.amount,t.fee,t.net FROM transactions t JOIN users u ON t.owner_id=u.id ORDER BY t.id DESC LIMIT 200",["created","wifi_name","description","amount","fee","net"])
@app.route('/super/online')
def super_online(): return super_table("All Online Users","SELECT u.wifi_name,s.voucher_code,s.username,s.user_ip,s.data_mb,s.started FROM sessions s JOIN users u ON s.owner_id=u.id WHERE s.online=1",["wifi_name","voucher_code","username","user_ip","data_mb","started"])
@app.route('/super/routers')
def super_routers(): return super_table("All Routers / NAS","SELECT r.name,u.wifi_name,r.ip,r.type,r.status FROM routers r JOIN users u ON r.owner_id=u.id",["name","wifi_name","ip","type","status"])
@app.route('/super/packages')
def super_packages(): return super_table("Package Templates","SELECT p.name,u.wifi_name,p.price,p.duration,p.speed,p.type FROM packages p JOIN users u ON p.owner_id=u.id",["name","wifi_name","price","duration","speed","type"])
@app.route('/super/support')
def super_support(): return super_table("All Support Tickets","SELECT t.id,u.wifi_name,t.subject,t.customer,t.priority,t.status,t.created FROM tickets t JOIN users u ON t.owner_id=u.id ORDER BY t.id DESC",["id","wifi_name","subject","customer","priority","status","created"])
@app.route('/super/audit')
def super_audit(): return super_table("Audit Logs","SELECT created,actor,action FROM audit ORDER BY id DESC LIMIT 200",["created","actor","action"])
@app.route('/super/revenue')
def super_revenue():
    u,r=guard(True)
    if r: return r
    date=request.args.get('date',''); ts=db().execute("SELECT t.*,u.wifi_name FROM transactions t JOIN users u ON t.owner_id=u.id WHERE t.created LIKE ? ORDER BY t.id DESC",(date+'%',)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['wifi_name']}</td><td>{t['amount']:,}</td><td><b>{t['fee']:,}</b></td><td>{t['net']:,}</td></tr>" for t in ts])
    return render(f"<div class='box'><h2>Revenue & Fees: UGX {sum(t['fee'] for t in ts):,}</h2><form><input type='date' name='date' value='{date}'><button class='btn'>Filter</button></form><table><tr><th>Date</th><th>WiFi</th><th>Amount</th><th>Fee</th><th>Reseller Gets</th></tr>{rows}</table></div>",u)
@app.route('/super/reports')
def super_reports():
    u,r=guard(True)
    if r: return r
    d=db(); by_type=d.execute("SELECT type,COUNT(*) c,SUM(amount) amt,SUM(fee) fee FROM transactions GROUP BY type").fetchall()
    rows="".join([f"<tr><td>{x['type']}</td><td>{x['c']}</td><td>{x['amt'] or 0:,}</td><td>{x['fee'] or 0:,}</td></tr>" for x in by_type])
    return render(f"<div class='box'><h2>Reports by Payment Type</h2><table><tr><th>Type</th><th>Count</th><th>Sales</th><th>Fees</th></tr>{rows}</table></div>"+chart(u['id'],True),u)
@app.route('/super/payouts')
def super_payouts():
    u,r=guard(True)
    if r: return r
    ps=db().execute("SELECT p.*,u.wifi_name FROM payouts p JOIN users u ON p.owner_id=u.id ORDER BY p.id DESC").fetchall()
    rows="".join([f"<tr><td>{p['created']}</td><td>{p['wifi_name']}</td><td>{p['payee']} {p['phone']}</td><td>UGX {p['amount']:,}</td><td>{p['method']}</td><td>{p['status']}</td><td><a href='/super/payout/{p['id']}/PAID'>Approve</a> | <a href='/super/payout/{p['id']}/REJECTED'>Reject</a></td></tr>" for p in ps])
    return render(f"<div class='box'><h2>Payout Requests</h2><table><tr><th>Date</th><th>WiFi</th><th>Payee</th><th>Amount</th><th>Method</th><th>Status</th><th>Action</th></tr>{rows}</table></div>",u)
@app.route('/super/payout/<int:id>/<status>')
def super_payout_action(id,status):
    u,r=guard(True)
    if r: return r
    db().execute("UPDATE payouts SET status=? WHERE id=?",(status,id)); db().commit(); audit(u['email'],f"payout {id} {status}"); return redirect('/super/payouts')
@app.route('/super/settings',methods=['GET','POST'])
def super_settings():
    u,r=guard(True)
    if r: return r
    if request.method=='POST':
        db().execute("UPDATE settings SET momo_pct=?,paper_pct=?,agent_pct=?,sms_fee=? WHERE id=1",(request.form['momo_pct'],request.form['paper_pct'],request.form['agent_pct'],request.form['sms_fee'])); db().commit()
    s=settings()
    return render(f"<div class='box'><h2>System Settings - RONCOM Rates</h2><form method='post'><label>MoMo %</label><input name='momo_pct' type='number' value='{s['momo_pct']}'><label>Paper %</label><input name='paper_pct' type='number' value='{s['paper_pct']}'><label>Agent %</label><input name='agent_pct' type='number' value='{s['agent_pct']}'><label>SMS Fee</label><input name='sms_fee' type='number' value='{s['sms_fee']}'><button class='btn'>Save Rates</button></form></div>",u)
@app.route('/super/<page>',methods=['GET','POST'])
def super_kv(page):
    u,r=guard(True)
    if r: return r
    fields={'sms':['Provider','API Key','Sender ID'],'gateways':['MTN MoMo Number','MTN API Key','Airtel Number','Airtel API Key','Flutterwave Key']}.get(page)
    if not fields: abort(404)
    if request.method=='POST':
        for i in range(len(fields)): setkv(f"super:{page}:{i}",request.form.get(f'f{i}',''))
    inputs=""
    for i,f in enumerate(fields):
        v = kv(f"super:{page}:{i}"); inputs += f"<label>{f}</label><input name='f{i}' value='{v}'>"
    return render(f"<div class='box'><h2>{page.title()}</h2><form method='post'>{inputs}<button class='btn'>Save</button></form></div>",u)

# RESELLER
@app.route('/reseller')
def reseller_home():
    u,r=guard()
    if r: return r
    if is_super(u): return redirect('/super')
    d=db(); s=settings(); q=lambda sql,p=(u['id'],): d.execute(sql,p).fetchone()[0]
    recent=d.execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 8",(u['id'],)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td>{t['fee']:,}</td><td>{t['net']:,}</td></tr>" for t in recent]) or "<tr><td colspan=5>No sales yet</td></tr>"
    return render(f"<h2>{u['wifi_name']} Dashboard</h2><p>{u['name']} | {u['location']}</p>"+cards([("Today Sales",f"UGX {q('SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=? AND created LIKE ?',(u['id'],today()+'%')):,}",''),("My Revenue",f"UGX {q('SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?'):,}",'after RONCOM fees'),("Fees Paid",f"UGX {q('SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?'):,}",f"MoMo {s['momo_pct']}% Paper {s['paper_pct']}%"),("Online Now",q("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1"),f"vouchers {q('SELECT COUNT(*) FROM vouchers WHERE owner_id=?')}"),("PPPoE Customers",q("SELECT COUNT(*) FROM customers WHERE owner_id=?"),''),("Wallet",f"UGX {q('SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?')-q('SELECT COALESCE(SUM(amount),0) FROM payouts WHERE owner_id=? AND status!=?',(u['id'],'REJECTED')):,}",'available')])+chart(u['id'],False)+f"<div class='box'><h3>Recent Sales</h3><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>Fee</th><th>You Get</th></tr>{rows}</table></div><a class='btn' href='/vouchers'>+ Voucher</a> <a class='btn btn-dark' href='/vouchers/bulk'>Bulk Vouchers</a> <a class='btn btn-light' href='/portal?wifi={u['wifi_name']}'>My Portal</a>",u)
def sell_voucher(u,pkg,typ):
    s=settings(); fee,pct=fee_calc(pkg['price'],typ,s); code=secrets.token_hex(3).upper(); d=db()
    d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,created) VALUES(?,?,?,?,?,?,?,?)",(u['id'],code,pkg['name'],pkg['price'],typ,fee,pkg['price']-fee,now()))
    d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(u['id'],pkg['price'],fee,pkg['price']-fee,typ,f"Voucher {code} {pkg['name']} {pct}%",now())); d.commit(); return code
@app.route('/vouchers',methods=['GET','POST'])
def vouchers():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?",(request.form['package_id'],u['id'])).fetchone()
        if pkg: sell_voucher(u,pkg,request.form['type'])
        return redirect('/vouchers')
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?",(u['id'],)).fetchall()
    opts="".join([f"<option value='{p['id']}'>{p['name']} UGX {p['price']:,}</option>" for p in pkgs])
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 100",(u['id'],)).fetchall()
    rows="".join([f"<tr><td><b>{v['code']}</b></td><td>{v['package']}</td><td>{v['price']:,}</td><td>{v['type']}</td><td>{v['fee']:,}</td><td>{v['owner_gets']:,}</td><td>{v['status']}</td></tr>" for v in vs])
    return render(f"<div class='box'><h2>Vouchers</h2><form method='post'><select name='package_id'>{opts}</select><select name='type'><option>Mobile Money</option><option>Paper</option><option>Agent</option></select><button class='btn'>Generate Voucher</button></form><br><a class='btn btn-dark' href='/vouchers/bulk'>Bulk (10/20/50)</a> <a class='btn btn-light' href='/vouchers/print'>Print Vouchers</a></div><div class='box'><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>Fee</th><th>You Get</th><th>Status</th></tr>{rows}</table></div>",u)
@app.route('/vouchers/bulk',methods=['GET','POST'])
def vouchers_bulk():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?",(request.form['package_id'],u['id'])).fetchone()
        count=int(request.form.get('count',1)); typ=request.form.get('type','Paper'); codes=[]
        for _ in range(min(count,100)): codes.append(sell_voucher(u,pkg,typ))
        rows="".join([f"<tr><td><b>{c}</b></td><td>{pkg['name']}</td><td>UGX {pkg['price']:,}</td><td>{typ}</td></tr>" for c in codes])
        return render(f"<div class='box'><h2>✅ {len(codes)} Vouchers Generated!</h2><p>{pkg['name']} | {typ}</p><button class='btn' onclick='window.print()'>🖨️ Print</button> <a class='btn btn-dark' href='/vouchers'>Back</a><table><tr><th>Code</th><th>Package</th><th>Price</th><th>Type</th></tr>{rows}</table></div>",u)
    opts="".join([f"<option value='{p['id']}'>{p['name']} UGX {p['price']:,}</option>" for p in d.execute("SELECT * FROM packages WHERE owner_id=?",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>🎫 Bulk Vouchers</h2><form method='post'><label>Package</label><select name='package_id'>{opts}</select><label>How Many? (Max 100)</label><input name='count' type='number' value='10' min='1' max='100' required><label>Type</label><select name='type'><option>Paper</option><option>Mobile Money</option><option>Agent</option></select><button class='btn'>Generate Bulk →</button></form></div>",u)
@app.route('/vouchers/print')
def vouchers_print():
    u,r=guard()
    if r: return r
    vs=db().execute("SELECT * FROM vouchers WHERE owner_id=? AND status='unused' ORDER BY id DESC LIMIT 50",(u['id'],)).fetchall()
    cards_html="".join([f"<div style='border:2px dashed #FF0000;border-radius:12px;padding:12px;text-align:center;background:#fff;color:#111'><b style='color:#FF0000;font-size:20px'>RONCOM</b><br><small>{u['wifi_name']}</small><br><div style='font-size:22px;font-weight:900;letter-spacing:2px;margin:8px 0'>{v['code']}</div><small>{v['package']} - UGX {v['price']:,}</small><br><small>{u['phone']}</small></div>" for v in vs])
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;background:#f5f5f5}} .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;max-width:900px;margin:20px auto;padding:0 15px}} @media(max-width:600px){{.grid{{grid-template-columns:1fr 1fr}}}} @media print{{.no-print{{display:none}}}}</style></head><body><div class='no-print' style='text-align:center;padding:15px'><h2>RONCOM Printable Vouchers - {u['wifi_name']}</h2><button onclick='window.print()' style='background:#FF0000;color:#fff;border:none;padding:12px 25px;border-radius:8px;font-weight:bold;cursor:pointer'>🖨️ Print</button> <a href='/vouchers'>Back</a></div><div class='grid'>{cards_html}</div><p style='text-align:center;font-size:12px'>© 2026 RONCOM</p></body></html>"
@app.route('/agent-pos',methods=['GET','POST'])
def agent_pos():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        pkg=d.execute("SELECT * FROM packages WHERE id=? AND owner_id=?",(request.form['package_id'],u['id'])).fetchone(); code=sell_voucher(u,pkg,'Agent')
        return render(f"<div class='box'><h2>Voucher Sold</h2><h1 style='color:{BRAND}'>{code}</h1><p>{pkg['name']} UGX {pkg['price']:,}</p><a class='btn' href='/agent-pos'>Sell Another</a></div>",u)
    opts="".join([f"<option value='{p['id']}'>{p['name']} UGX {p['price']:,}</option>" for p in d.execute("SELECT * FROM packages WHERE owner_id=?",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Agent PoS</h2><form method='post'><select name='package_id'>{opts}</select><button class='btn'>Sell</button></form></div>",u)
@app.route('/packages',methods=['GET','POST'])
def packages():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO packages(owner_id,name,price,duration,speed,type) VALUES(?,?,?,?,?,?)",(u['id'],request.form['name'],request.form['price'],request.form['duration'],request.form['speed'],request.form['type'])); d.commit(); return redirect('/packages')
    rows="".join([f"<tr><td>{p['name']}</td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td>{p['speed']}</td><td>{p['type']}</td><td><a href='/package/delete/{p['id']}'>Delete</a></td></tr>" for p in d.execute("SELECT * FROM packages WHERE owner_id=?",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Packages</h2><form method='post'><input name='name' required placeholder='Name'><input name='price' type='number' required placeholder='Price'><select name='duration'><option>3h</option><option>24h</option><option>7d</option><option>30d</option></select><input name='speed' value='10M/10M'><select name='type'><option>hotspot</option><option>pppoe</option></select><button class='btn'>Add Package</button></form><table><tr><th>Name</th><th>Price</th><th>Duration</th><th>Speed</th><th>Type</th><th></th></tr>{rows}</table></div>",u)
@app.route('/package/delete/<int:id>')
def pkg_delete(id):
    u,r=guard(); db().execute("DELETE FROM packages WHERE id=? AND owner_id=?",(id,u['id'])); db().commit(); return redirect('/packages')
@app.route('/customers',methods=['GET','POST'])
def customers():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        f=request.form; d.execute("INSERT INTO customers(owner_id,name,phone,username,password,plan,price,due_date,paid) VALUES(?,?,?,?,?,?,?,?,?)",(u['id'],f['name'],f['phone'],f['username'],f['password'],f['plan'],f['price'],f['due'],1 if 'paid' in f else 0)); d.commit(); return redirect('/customers')
    rows="".join([f"<tr><td>{c['name']}</td><td>{c['phone']}</td><td>{c['username']}</td><td>{c['plan']}</td><td>{c['price']:,}</td><td>{c['due_date']}</td><td>{'Paid' if c['paid'] else 'NOT PAID'}</td><td><a href='/customer/{c['id']}/pay'>Mark Paid</a> | <a href='/customer/{c['id']}/block'>Block</a></td></tr>" for c in d.execute("SELECT * FROM customers WHERE owner_id=?",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>PPPoE / Monthly Customers</h2><form method='post'><input name='name' required placeholder='Name'><input name='phone' required placeholder='Phone'><input name='username' required placeholder='PPPoE Username'><input name='password' required placeholder='PPPoE Password'><select name='plan'><option>Monthly</option><option>Weekly</option></select><input name='price' type='number' required placeholder='Price'><input type='date' name='due' required><label><input type='checkbox' name='paid' style='width:auto'> Paid</label><button class='btn'>Add Customer</button></form><table><tr><th>Name</th><th>Phone</th><th>Username</th><th>Plan</th><th>Price</th><th>Due</th><th>Status</th><th></th></tr>{rows}</table></div>",u)
@app.route('/customer/<int:id>/<action>')
def customer_action(id,action):
    u,r=guard(); db().execute("UPDATE customers SET paid=?,status=? WHERE id=? AND owner_id=?",(1 if action=='pay' else 0,'active' if action=='pay' else 'blocked',id,u['id'])); db().commit(); return redirect('/customers')
@app.route('/monitor')
def monitor():
    u,r=guard()
    if r: return r
    ss=db().execute("SELECT * FROM sessions WHERE owner_id=? AND online=1",(u['id'],)).fetchall()
    rows="".join([f"<tr><td>{s['voucher_code'] or s['username']}</td><td>{s['user_ip']}</td><td>{s['data_mb']} MB</td><td>{s['started']}</td><td><a href='/disconnect/{s['id']}'>Disconnect</a></td></tr>" for s in ss])
    return render(f"<div class='box'><h2>Live Monitor - Online {len(ss)}</h2><table><tr><th>User/Voucher</th><th>IP</th><th>Data</th><th>Started</th><th></th></tr>{rows}</table></div>",u)
@app.route('/disconnect/<int:id>')
def disconnect(id):
    u,r=guard(); d=db()
    if is_super(u): d.execute("UPDATE sessions SET online=0 WHERE id=?",(id,))
    else: d.execute("UPDATE sessions SET online=0 WHERE id=? AND owner_id=?",(id,u['id']))
    d.commit(); return redirect('/monitor')
@app.route('/sales')
def sales(): return redirect('/reseller')
@app.route('/transactions')
def transactions():
    u,r=guard()
    if r: return r
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td>{t['fee']:,}</td><td>{t['net']:,}</td></tr>" for t in db().execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 100",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Transactions</h2><table><tr><th>Date</th><th>Description</th><th>Amount</th><th>Fee</th><th>You Get</th></tr>{rows}</table></div>",u)
@app.route('/fees')
def fees():
    u,r=guard(); s=settings(); total=db().execute("SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?",(u['id'],)).fetchone()[0]
    return render(f"<div class='box'><h2>Fees Paid to RONCOM</h2><h1 style='color:{BRAND}'>UGX {total:,}</h1><p>MoMo {s['momo_pct']}% Paper {s['paper_pct']}% Agent {s['agent_pct']}%</p></div>",u)
@app.route('/wallet')
def wallet():
    u,r=guard(); d=db(); net=d.execute("SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?",(u['id'],)).fetchone()[0]; out=d.execute("SELECT COALESCE(SUM(amount),0) FROM payouts WHERE owner_id=? AND status!='REJECTED'",(u['id'],)).fetchone()[0]
    return render(cards([("Wallet Balance",f"UGX {net-out:,}",'available'),("Total Earned",f"UGX {net:,}",''),("Withdrawn",f"UGX {out:,}",'')])+"<br><a class='btn' href='/payouts'>Withdraw</a>",u)
@app.route('/payouts',methods=['GET','POST'])
def payouts():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO payouts(owner_id,phone,payee,amount,method,created) VALUES(?,?,?,?,?,?)",(u['id'],request.form['phone'],request.form['payee'],request.form['amount'],request.form['method'],now())); d.commit(); return redirect('/payouts')
    rows="".join([f"<tr><td>{p['created']}</td><td>{p['payee']} {p['phone']}</td><td>UGX {p['amount']:,}</td><td>{p['method']}</td><td>{p['status']}</td></tr>" for p in d.execute("SELECT * FROM payouts WHERE owner_id=? ORDER BY id DESC",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Withdraw / Payouts</h2><form method='post'><input name='phone' required placeholder='Phone'><input name='payee' required placeholder='Payee name'><input name='amount' type='number' required><select name='method'><option>MTN</option><option>Airtel</option><option>Bank</option></select><button class='btn'>Request Payout</button></form><table><tr><th>Date</th><th>Payee</th><th>Amount</th><th>Method</th><th>Status</th></tr>{rows}</table></div>",u)
@app.route('/router',methods=['GET','POST'])
def router():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO routers(owner_id,name,ip,type,created) VALUES(?,?,?,?,?)",(u['id'],request.form['name'],request.form['ip'],request.form['type'],now())); d.commit(); return redirect('/router')
    rows="".join([f"<tr><td>{x['name']}</td><td>{x['ip']}</td><td>{x['type']}</td><td><span class='badge'>{x['status']}</span></td></tr>" for x in d.execute("SELECT * FROM routers WHERE owner_id=?",(u['id'],)).fetchall()])
    online=d.execute("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1",(u['id'],)).fetchone()[0]
    return render(cards([("Router Status","ONLINE",''),("Connected Users",online,''),("Uptime","-",'')])+f"<div class='box'><h2>My Routers</h2><form method='post'><input name='name' required placeholder='Main Router'><input name='ip' required placeholder='192.168.88.1'><select name='type'><option>MikroTik</option><option>Ruijie</option><option>Omada</option><option>Other</option></select><button class='btn'>Add Router</button></form><table><tr><th>Name</th><th>IP</th><th>Type</th><th>Status</th></tr>{rows}</table><br><a class='btn' href='/router/script'>MikroTik Scripts</a></div>",u)
SCRIPTS={"1 Hotspot Setup":"/interface bridge add name=bridge-hotspot\n/ip address add address=192.168.88.1/24 interface=bridge-hotspot\n/ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200\n/ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no\n/ip hotspot profile add name=roncom-profile hotspot-address=192.168.88.1 login-by=http-chap,http-pap html-directory=hotspot\n/ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no\n/ip hotspot user profile add name=DAILY session-timeout=1d rate-limit=10M/10M shared-users=1\n/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade","2 Auto-Fix":"/ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes\n:do { /ip hotspot set [find name=roncom-hotspot] disabled=no } on-error={}\n:put \"RONCOM AUTO-FIX DONE\"","3 PPPoE Server":"/ip pool add name=pppoe-pool ranges=10.10.10.10-10.10.10.200\n/ppp profile add name=roncom-pppoe local-address=10.10.10.1 remote-address=pppoe-pool rate-limit=10M/10M\n/interface pppoe-server server add service-name=roncom-pppoe interface=ether2 default-profile=roncom-pppoe disabled=no","4 Load Balance 2 WAN":"/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=WAN1\n/ip firewall mangle add chain=prerouting in-interface=bridge-hotspot connection-mark=no-mark per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=WAN2","5 Ruijie / Omada VLANs":"VLAN10 Mgmt 192.168.10.0/24 | VLAN20 Hotspot 192.168.88.0/24 | VLAN30 PPPoE 10.10.10.0/24 | VLAN40 Guest 192.168.40.0/24\nSSID = VLAN20"}
@app.route('/router/script')
def router_script():
    u,r=guard()
    if r: return r
    body="".join([f"<div class='box'><h3>{k}</h3><button class='btn' onclick=\"cp('s{i}','m{i}')\">Copy</button> <span id='m{i}'></span><pre id='s{i}'>{v}</pre></div>" for i,(k,v) in enumerate(SCRIPTS.items())])
    return render(body,u)
@app.route('/staff',methods=['GET','POST'])
def staff():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO staff(owner_id,name,email,role) VALUES(?,?,?,?)",(u['id'],request.form['name'],request.form['email'],request.form['role'])); d.commit(); return redirect('/staff')
    rows=f"<tr><td>{u['name']}</td><td>{u['email']}</td><td>Owner</td><td>active</td></tr>"+"".join([f"<tr><td>{s['name']}</td><td>{s['email']}</td><td>{s['role']}</td><td>{s['status']}</td></tr>" for s in d.execute("SELECT * FROM staff WHERE owner_id=?",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Staff & Roles</h2><p>Owner: full | Agent: sell vouchers | Staff: view sales</p><form method='post'><input name='name' required><input name='email' required><select name='role'><option>Agent</option><option>Staff</option><option>Admin</option></select><button class='btn'>Add Staff</button></form><table><tr><th>Name</th><th>Email</th><th>Role</th><th>Status</th></tr>{rows}</table></div>",u)
@app.route('/analytics')
def analytics():
    u,r=guard(); d=db(); cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?",(u['id'],)).fetchone()[0]; tot=d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=?",(u['id'],)).fetchone()[0]
    return render(cards([("Data Used",f"{round(cnt*1.8+12.5,1)} GB",''),("Vouchers Sold",cnt,''),("Revenue",f"UGX {tot:,}",''),("Peak Hour","7-9 PM",'')])+chart(u['id'],False)+"<div class='box'><h3>Device Split</h3><p>Phones 82% | Laptops 12% | Other 6%</p></div>",u)
@app.route('/support',methods=['GET','POST'])
def support():
    u,r=guard()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO tickets(owner_id,subject,customer,priority,message,created) VALUES(?,?,?,?,?,?)",(u['id'],request.form['subject'],request.form['customer'],request.form['priority'],request.form.get('message',''),now())); d.commit(); return redirect('/support')
    rows="".join([f"<tr><td>#T-{1000+t['id']}</td><td>{t['subject']}</td><td>{t['customer']}</td><td>{t['priority']}</td><td>{t['status']}</td></tr>" for t in d.execute("SELECT * FROM tickets WHERE owner_id=? ORDER BY id DESC",(u['id'],)).fetchall()])
    return render(f"<div class='box'><h2>Support Tickets</h2><form method='post'><input name='customer' required placeholder='Customer'><input name='subject' required placeholder='Subject'><select name='priority'><option>Low</option><option>Medium</option><option>High</option></select><textarea name='message'></textarea><button class='btn'>New Ticket</button></form><table><tr><th>ID</th><th>Subject</th><th>Customer</th><th>Priority</th><th>Status</th></tr>{rows}</table></div>",u)
@app.route('/captive',methods=['GET','POST'])
def captive():
    u,r=guard()
    if r: return r
    if request.method=='POST':
        for k in ['wa','support','momo']: setkv(f"{u['id']}:{k}",request.form.get(k,''))
    wa,support,momo=kv(f"{u['id']}:wa",'256700000000'),kv(f"{u['id']}:support",u['phone']),kv(f"{u['id']}:momo",u['phone'])
    tpl=f"{u['wifi_name']} login.html | WhatsApp {wa} | Support {support} | MoMo {momo}\nBuy: https://wa.me/{wa}?text=I want DAILY"
    return render(f"<div class='box'><h2>Captive Portal</h2><form method='post'><label>WhatsApp</label><input name='wa' value='{wa}'><label>Support Phone</label><input name='support' value='{support}'><label>MoMo</label><input name='momo' value='{momo}'><button class='btn'>Save Numbers</button></form><pre id='cap'>{tpl}</pre><button class='btn' onclick=\"cp('cap','cm')\">Copy</button> <span id='cm'></span></div>",u)
@app.route('/remote',methods=['GET','POST'])
def remote():
    u,r=guard(); msg="Device added" if request.method=='POST' else ""
    return render(f"<div class='box'><h2>Remote Access</h2><p>{msg}</p><input value='https://roncom-{u['id']}.onrender.com' readonly><form method='post'><input name='device' required placeholder='Device name'><button class='btn'>Add Device</button></form></div>",u)
@app.route('/settings',methods=['GET','POST'])
def settings_page():
    u,r=guard()
    if r: return r
    if request.method=='POST':
        d=db(); f=request.form
        if f.get('password'): d.execute("UPDATE users SET name=?,wifi_name=?,location=?,phone=?,password=? WHERE id=?",(f['name'],f['wifi_name'],f['location'],f['phone'],h(f['password']),u['id']))
        else: d.execute("UPDATE users SET name=?,wifi_name=?,location=?,phone=? WHERE id=?",(f['name'],f['wifi_name'],f['location'],f['phone'],u['id']))
        d.commit(); u=me()
    return render(f"<div class='box'><h2>Settings / Profile</h2><form method='post'><label>Name</label><input name='name' value='{u['name']}'><label>WiFi Name</label><input name='wifi_name' value='{u['wifi_name']}'><label>Location</label><input name='location' value='{u['location']}'><label>Phone</label><input name='phone' value='{u['phone']}'><label>New Password</label><input name='password' type='password' placeholder='blank = keep'><button class='btn'>Save Settings</button></form></div>",u)

# ============================================================
# CAPTIVE PORTAL LOGIN - ZenFi Style
# ============================================================
@app.route('/hotspot')
@app.route('/captive-login')
@app.route('/login-hotspot')
def hotspot_login():
    wifi = request.args.get('wifi', 'RONCOM')
    d = db(); owner = d.execute("SELECT * FROM users WHERE wifi_name=?", (wifi,)).fetchone() or d.execute("SELECT * FROM users WHERE email=?", (SUPER_EMAIL,)).fetchone()
    pkgs = d.execute("SELECT * FROM packages WHERE owner_id=?", (owner['id'],)).fetchall()
    session['portal_owner'] = owner['id']
    pkg_cards = "".join([f"<div style='display:flex;justify-content:space-between;background:#fff;padding:12px;border-radius:10px;margin:6px 0;border:1px solid #FFE5E5'><b>{p['name']} <small style='color:#888'>{p['duration']}</small></b><b style='color:#FF0000'>UGX {p['price']:,}</b></div>" for p in pkgs])
    pkg_opts = "".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']:,}</option>" for p in pkgs])
    return f"""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>{owner['wifi_name']} - RONCOM WiFi Login</title><style>*{{box-sizing:border-box}}body{{font-family:Arial;margin:0;background:#1A0000;color:#fff;text-align:center}}.top{{background:#FF0000;padding:20px}} .top h1{{margin:0;font-size:32px}} .wrap{{max-width:420px;margin:-10px auto 20px;background:#fff;color:#111;border-radius:18px;padding:20px;box-shadow:0 10px 30px rgba(0,0,0,.4)}}.tabs{{display:flex;gap:8px;margin-bottom:15px}} .tab{{flex:1;padding:12px;border-radius:10px;border:2px solid #FF0000;font-weight:800;cursor:pointer;background:#fff;color:#FF0000}} .tab.active{{background:#FF0000;color:#fff}}input,select{{width:100%;padding:13px;margin:7px 0;border:2px solid #E5E7EB;border-radius:10px}} .btn{{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:10px;font-weight:900;font-size:16px;cursor:pointer;margin-top:8px}}</style></head><body><div class='top'><h1>RONCOM</h1><p>{owner['wifi_name']} WiFi</p><p>Fast • Cheap • Reliable</p></div><div class='wrap'><div class='tabs'><div class='tab active' onclick="show('voucher')">VOUCHER</div><div class='tab' onclick="show('buy')">BUY WiFi</div></div><div id='voucherDiv'><h2 style='margin:0'>Welcome Back!</h2><p style='color:#888;font-size:13px'>Enter voucher code to connect</p><form method='post' action='/hotspot/connect'><input name='code' placeholder='Enter Voucher Code' required style='text-transform:uppercase;text-align:center;font-weight:900;font-size:18px;letter-spacing:2px'><button class='btn'>CONNECT NOW</button></form><p style='font-size:12px;color:#888'>No voucher? Click BUY WiFi above</p></div><div id='buyDiv' style='display:none'><h2 style='margin:0'>Buy WiFi Instantly</h2>{pkg_cards}<form method='post' action='/portal/pay'><select name='pkg_id'>{pkg_opts}</select><input name='phone' placeholder='MoMo Number' required><select name='network'><option>MTN MoMo</option><option>Airtel Money</option></select><button class='btn'>PAY WITH MoMo</button></form></div><div style='background:#FFF0F0;padding:12px;border-radius:10px;margin-top:15px;text-align:left;font-size:13px'><b>Need Help?</b><br>WhatsApp: {owner['phone']}<br>Location: {owner['location']}<br>Seller: {owner['name']}</div></div><p style='font-size:11px;opacity:.7'>© 2026 RONCOM • Powered by RONCOM Billing</p><script>function show(t){{document.getElementById('voucherDiv').style.display=t=='voucher'?'block':'none';document.getElementById('buyDiv').style.display=t=='buy'?'block':'none';document.querySelectorAll('.tab').forEach(e=>e.classList.remove('active'));event.target.classList.add('active');}}</script></body></html>"""
@app.route('/hotspot/connect',methods=['POST'])
def hotspot_connect():
    code = request.form['code'].strip().upper(); d = db(); v = d.execute("SELECT * FROM vouchers WHERE code=?", (code,)).fetchone()
    if not v: return f"<div style='font-family:Arial;text-align:center;padding:40px'><h1 style='color:red'>Invalid Voucher</h1><p>{code} not found</p><a href='/hotspot' style='background:#FF0000;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none'>Try Again</a></div>"
    if v['status']=='used': return f"<div style='font-family:Arial;text-align:center;padding:40px'><h1 style='color:red'>Voucher Already Used</h1><p>{code} used at {v['used_at']}</p><a href='/hotspot' style='background:#FF0000;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none'>Buy New</a></div>"
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,now())); d.execute("UPDATE vouchers SET status='used',used_at=? WHERE code=?",(now(),code)); d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px;background:#1A0000;color:#fff;min-height:100vh'><div style='background:#fff;color:#111;max-width:400px;margin:auto;padding:30px;border-radius:18px'><h1 style='color:green'>Connected!</h1><p>Voucher: <b style='color:#FF0000'>{code}</b><br>Package: {v['package']}<br>Price: UGX {v['price']:,}</p><p style='background:#DCFCE7;padding:12px;border-radius:10px'>You are now ONLINE. Enjoy RONCOM WiFi!</p><a href='https://google.com' style='background:#FF0000;color:#fff;padding:13px 25px;border-radius:10px;text-decoration:none;font-weight:bold'>Start Browsing</a></div><p style='font-size:12px;opacity:.7'>© 2026 RONCOM</p></div>"

@app.route('/hotspot/packages')
def hotspot_packages():
    wifi = request.args.get('wifi', 'RONCOM'); d = db(); owner = d.execute("SELECT * FROM users WHERE wifi_name=?", (wifi,)).fetchone() or d.execute("SELECT * FROM users WHERE email=?", (SUPER_EMAIL,)).fetchone()
    pkgs = d.execute("SELECT * FROM packages WHERE owner_id=?", (owner['id'],)).fetchall()
    cards_html = "".join([f"<div style='background:#fff;color:#111;border-radius:16px;overflow:hidden;box-shadow:0 4px 15px rgba(0,0,0,.15)'><div style='background:#FF0000;color:#fff;padding:15px;text-align:center'><h3 style='margin:0'>{p['name']}</h3><small>{p['duration']} | {p['speed']}</small></div><div style='padding:18px;text-align:center'><div style='font-size:28px;font-weight:900'>UGX {p['price']:,}</div><form method='post' action='/portal/pay'><input type='hidden' name='pkg_id' value='{p['id']}'><input name='phone' placeholder='MoMo 077...' required style='width:100%;padding:11px;margin:6px 0;border:2px solid #eee;border-radius:9px'><button style='width:100%;background:#FF0000;color:#fff;border:none;padding:13px;border-radius:9px;font-weight:900;cursor:pointer'>BUY WITH MoMo</button></form></div></div>" for p in pkgs])
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;margin:0;background:#FFF0F0}} .top{{background:#FF0000;color:#fff;padding:20px;text-align:center}} .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:15px;max-width:1000px;margin:20px auto;padding:0 15px}}</style></head><body><div class='top'><h1 style='margin:0'>RONCOM</h1><p>{owner['wifi_name']} - Packages</p><a href='/hotspot?wifi={owner['wifi_name']}' style='color:#fff'>Back to Login</a></div><div class='grid'>{cards_html}</div><p style='text-align:center;font-size:12px;color:#888'>© 2026 RONCOM | Help: {owner['phone']}</p></body></html>"

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)))
