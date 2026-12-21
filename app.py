# ============================================================
# RONCOM - MERGED FINAL: SUPER ADMIN + OLD SELLER DASHBOARD
# Separate dashboards: Seller /dashboard ONLY (no Super menu)
#                      Super  /super     ONLY (no Seller menu)
# Super Dashboard + Login = DARK like Seller photo
# Super: roncom256@gmail.com / roncom123
# Register -> auto-login -> /dashboard
# Colour: #FF0000 LOCKED | Fees: MoMo 10% Paper 3% Agent 3% SMS 35
# Run: pip install flask && python roncom_merged_final.py
# ============================================================
import sqlite3, secrets, hashlib, datetime, os, random
from flask import Flask, request, redirect, session, g, render_template_string, abort
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "roncom-secret-2026")
DB = os.environ.get("DB", "roncom.db")
SUPER_EMAIL = "roncom256@gmail.com"
BRAND = "#FF0000"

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
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,phone TEXT UNIQUE,wifi_name TEXT,location TEXT,password TEXT,role TEXT DEFAULT 'reseller',status TEXT DEFAULT 'active',created TEXT);
    CREATE TABLE IF NOT EXISTS packages(id INTEGER PRIMARY KEY,owner_id INT,name TEXT,price INT,duration TEXT,speed TEXT DEFAULT '10M/10M',type TEXT DEFAULT 'hotspot',uplink TEXT DEFAULT 'Unlimited',downlink TEXT DEFAULT 'Unlimited',data_limit TEXT DEFAULT 'Unlimited',commission INT DEFAULT 0,active INT DEFAULT 1);
    CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY,owner_id INT,code TEXT UNIQUE,package TEXT,price INT,type TEXT,fee INT DEFAULT 0,owner_gets INT DEFAULT 0,status TEXT DEFAULT 'unused',created TEXT,used_at TEXT);
    CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,owner_id INT,name TEXT,phone TEXT,username TEXT,password TEXT,plan TEXT,price INT,due_date TEXT,paid INT DEFAULT 0,status TEXT DEFAULT 'active',type TEXT DEFAULT 'pppoe');
    CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,owner_id INT,voucher_code TEXT,username TEXT,user_ip TEXT,mac TEXT,data_mb INT DEFAULT 0,online INT DEFAULT 1,started TEXT);
    CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY,owner_id INT,amount INT,fee INT,net INT,type TEXT,description TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS payouts(id INTEGER PRIMARY KEY,owner_id INT,phone TEXT,payee TEXT,amount INT,method TEXT,status TEXT DEFAULT 'PENDING',created TEXT);
    CREATE TABLE IF NOT EXISTS disbursements(id INTEGER PRIMARY KEY,owner_id INT,phone TEXT,payee TEXT,amount INT,method TEXT,status TEXT,created_at TEXT);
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
        for n,p,dur in [("3-HOURS",500,"3 Hours"),("12-HOURS",1000,"12 Hours"),("DAILY",1000,"24 Hours"),("WEEKLY",6000,"1 Weeks"),("MONTHLY",20000,"30 Days")]:
            c.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
    d.commit(); d.close()
init()

def settings():
    d=sqlite3.connect(DB); d.row_factory=sqlite3.Row
    s=d.execute("SELECT * FROM settings WHERE id=1").fetchone(); d.close(); return s
def me():
    return db().execute("SELECT * FROM users WHERE id=?",(session['uid'],)).fetchone() if 'uid' in session else None
def is_super(u): return bool(u and u['role']=='super')
def audit(actor,action):
    try: db().execute("INSERT INTO audit(actor,action,created) VALUES(?,?,?)",(actor,action,now())); db().commit()
    except: pass
def kv(k,default=""):
    r=db().execute("SELECT value FROM kv WHERE key=?",(k,)).fetchone(); return r[0] if r else default
def setkv(k,v): db().execute("INSERT OR REPLACE INTO kv VALUES(?,?)",(k,v)); db().commit()
def guard_super():
    u=me()
    if not u or not is_super(u): return None, redirect('/login')
    return u, None
def guard_seller():
    u=me()
    if not u: return None, redirect('/login')
    if is_super(u): return None, redirect('/super')
    if u['status']!='active': return None, redirect('/login')
    return u, None
def seed_packages(oid):
    d=db()
    if d.execute("SELECT COUNT(*) FROM packages WHERE owner_id=?",(oid,)).fetchone()[0]==0:
        for n,p,dur in [("3-HOURS",500,"3 Hours"),("12-HOURS",1000,"12 Hours"),("DAILY",1000,"24 Hours"),("WEEKLY",6000,"1 Weeks")]:
            d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(oid,n,p,dur))
        d.commit()
def balance(oid):
    d=db()
    net=d.execute("SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?",(oid,)).fetchone()[0]
    if not net:
        net=int(d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?",(oid,)).fetchone()[0]*0.9)
    out=d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?",(oid,)).fetchone()[0]
    out+=d.execute("SELECT COALESCE(SUM(amount),0) FROM payouts WHERE owner_id=? AND status='PAID'",(oid,)).fetchone()[0]
    return int(net)-int(out)
def record_sale(oid,code,pkg,price,kind):
    s=settings(); pct={'Mobile Money':s['momo_pct'],'Paper':s['paper_pct'],'Agent':s['agent_pct']}.get(kind,s['momo_pct'])
    fee=int(price*pct/100); d=db()
    d.execute("INSERT OR IGNORE INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,status,created) VALUES(?,?,?,?,?,?,?,?,?)",
              (oid,code,pkg,price,kind,fee,price-fee,'unused',now()))
    d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",
              (oid,price,fee,price-fee,kind,f"{kind} {code} {pkg}",now())); d.commit()
    return fee

# ---------------- LAYOUTS - DARK LIKE PHOTO ----------------
SUPER_BASE = """<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>RONCOM Super</title><style>
*{box-sizing:border-box;scrollbar-color:#FF0000 #0f172a;scrollbar-width:thin}
::-webkit-scrollbar{width:4px!important;height:4px!important}::-webkit-scrollbar-thumb{background:#FF0000!important;border-radius:10px!important}
body{font-family:Arial;margin:0;background:#0f172a;color:#fff}
.top{background:#111c33;padding:14px 20px;display:flex;justify-content:space-between;position:sticky;top:0;z-index:9;border-bottom:1px solid #1e293b;box-shadow:0 0 20px rgba(255,0,0,.35)}
.logo{font-size:26px;font-weight:900;color:#FF0000} .logo span{color:#fff}.top a{color:#FF0000;font-weight:800;text-decoration:none;font-size:13px}
.side{width:245px;background:#111c33;position:fixed;top:57px;bottom:0;padding:14px;overflow-y:auto;border-right:1px solid #1e293b}
.side a{color:#cbd5e1;display:block;padding:10px 12px;text-decoration:none;border-radius:10px;margin:3px 0;font-size:14px;font-weight:600}
.side a:hover,.side a.on{background:#FF0000;color:#fff;box-shadow:0 0 15px rgba(255,0,0,.6)}
.sec{color:#FF8080;font-size:11px;font-weight:900;letter-spacing:1.4px;margin:16px 8px 5px}
.main{margin-left:245px;padding:20px}.box{background:#1e293b;padding:20px;border-radius:14px;margin:12px 0;border:1px solid #334155;border-top:4px solid #FF0000;box-shadow:0 0 20px rgba(255,0,0,.25)}
.card{background:#1e293b;padding:18px;border-radius:14px;display:inline-block;min-width:205px;margin:6px;border:1px solid #334155;border-top:4px solid #FF0000;vertical-align:top;box-shadow:0 0 18px rgba(255,0,0,.25)}
.card h3{margin:0;font-size:12px;color:#94a3b8;text-transform:uppercase}.card h2{margin:8px 0;font-size:26px;color:#fff}.card p{margin:0;color:#94a3b8;font-size:13px}
.btn{background:#FF0000;color:#fff;padding:11px 17px;border:none;border-radius:11px;text-decoration:none;display:inline-block;font-weight:800;cursor:pointer;box-shadow:0 0 12px rgba(255,0,0,.5)}
.btn-dark{background:#334155}.btn-green{background:#22c55e}.btn-light{background:#334155;color:#fff}
input,select,textarea{width:100%;padding:11px;border:1px solid #334155;border-radius:11px;margin:6px 0;background:#0f172a;color:#fff}
table{width:100%;border-collapse:collapse}th{color:#94a3b8;padding:11px;text-align:left;font-weight:normal;border-bottom:1px solid #334155}td{padding:10px;border-bottom:1px solid #1e293b;font-size:14px;color:#e2e8f0}
.badge{padding:4px 10px;border-radius:20px;font-size:12px;font-weight:800;background:#FF0000;color:#fff}.badge.red{background:#E11D48}.badge-green{background:#22c55e;color:#fff;padding:4px 10px;border-radius:20px;font-size:12px}
h1,h2,h3{color:#fff}
@media(max-width:760px){.side{position:relative;width:100%;top:0}.main{margin-left:0}}
</style></head><body><div class='top'><div class='logo'>🔴 RON<span>COM</span> <span style='font-size:12px;color:#94a3b8'>Super</span></div><div><a href='/'>Home</a> &nbsp;<a href='/hotspot'>Hotspot</a> &nbsp;<a href='/super'>Super</a></div></div>
<div class='side'><div class='sec'>SUPER ADMIN ONLY</div>
<a href='/super'>🏠 Overview</a><a href='/super/resellers'>👥 WiFi Resellers</a><a href='/super/vouchers'>🎟 All Vouchers</a><a href='/super/transactions'>💸 All Transactions</a><a href='/super/revenue'>💰 Revenue & Fees</a><a href='/super/payouts'>🧾 Payouts</a><a href='/super/routers'>📡 Routers / NAS</a><a href='/super/online'>🟢 Online Users</a><a href='/super/packages'>📦 Package Templates</a><a href='/super/support'>🛟 Support Tickets</a><a href='/super/sms'>💬 SMS Settings</a><a href='/super/gateways'>💳 Payment Gateways</a><a href='/super/reports'>📊 Reports</a><a href='/super/audit'>📜 Audit Logs</a><a href='/super/settings'>⚙ System Settings</a>
<div class='sec'>ACCOUNT</div><a href='/logout'>🚪 Logout</a></div><div class='main'>{{content|safe}}</div></body></html>"""

SELLER_CSS = """<style>
.side::-webkit-scrollbar{width:4px!important}.side::-webkit-scrollbar-thumb{background:#FF0000!important;border-radius:10px!important;min-height:8px!important}
::-webkit-scrollbar{width:4px!important;height:4px!important}::-webkit-scrollbar-thumb{background:#FF0000!important;border-radius:10px!important;min-height:8px!important}
*{scrollbar-color:#FF0000 #0f172a;scrollbar-width:thin;box-sizing:border-box}
body{margin:0;font-family:Arial;background:#0f172a;color:white}.wrap{display:flex}
.side{width:240px;background:#111c33;padding:16px 16px 100px;height:100vh;position:fixed;overflow-y:scroll;border-right:1px solid #1e293b}
.side a{display:block;color:#cbd5e1;text-decoration:none;padding:10px;border-radius:8px;font-size:14px}
.side a:hover,.side a.on{background:#FF0000;color:white}
.drop{cursor:pointer;display:flex;justify-content:space-between;color:#cbd5e1;padding:10px;border-radius:8px;font-size:14px}
.main{flex:1;padding:20px;margin-left:240px;overflow-y:auto;max-height:100vh}
.top{display:flex;justify-content:space-between;align-items:center;position:relative}
table{width:100%;border-collapse:collapse}th,td{padding:13px;text-align:left;border-bottom:1px solid #1e293b;font-size:14px}th{color:#94a3b8;font-weight:normal}
button{background:#FF0000;color:white;border:0;padding:10px 16px;border-radius:8px;font-weight:bold;cursor:pointer}
input,select,textarea{padding:11px;border-radius:8px;border:1px solid #334155;background:#1e293b;color:white;width:100%;margin:6px 0}
.menu{display:none;background:#1e293b;border:1px solid #334155;border-radius:10px;padding:10px;z-index:99}
.card{background:#1e293b;border-radius:14px;padding:18px;border:1px solid #334155}.red-top{border-top:4px solid #FF0000!important}
.badge{background:#FF0000;color:white;padding:4px 12px;border-radius:20px;font-size:12px}
.badge-green{background:#22c55e;color:white;padding:4px 10px;border-radius:20px;font-size:12px}
.badge-grey{background:#e2e8f0;color:#111;padding:4px 10px;border-radius:20px;font-size:12px}
.badge-yellow{background:#eab308;color:#111;padding:4px 12px;border-radius:20px;font-size:12px}
.pgbtn{background:#1e293b!important;color:#94a3b8!important;border:1px solid #334155!important}
.sw{position:relative;display:inline-block;width:44px;height:24px}.sw input{opacity:0;width:0;height:0}
.sw span{position:absolute;inset:0;background:#334155;border-radius:20px}
.sw span:before{content:'';position:absolute;width:18px;height:18px;background:#94a3b8;border-radius:50%;top:3px;left:3px}
.sw input:checked+span{background:#e2e8f0}.sw input:checked+span:before{left:23px;background:#0f172a}
.bar{width:28px;background:#FF0000;border-radius:4px 4px 0 0}
pre{background:#0f172a;border:1px solid #334155;border-radius:10px;padding:14px;overflow:auto;font-size:12px;line-height:1.5;white-space:pre-wrap;color:#e2e8f0;max-height:380px}
@media(max-width:700px){.side{display:none}.main{margin-left:0}}
</style>"""
SELLER_JS = """<script>
function tog(id){var t=document.getElementById(id);var was=t.style.display=='block';['profileMenu','themeMenu','colMenu','salesDrop','usersDrop','floatDrop','setDrop'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'});t.style.display=was?'none':'block';if(event)event.stopPropagation()}
document.addEventListener('click',function(){['profileMenu','themeMenu','colMenu'].forEach(function(x){var e=document.getElementById(x);if(e)e.style.display='none'})})
function updateSel(){var cks=document.querySelectorAll('.rowck');var n=0;cks.forEach(function(c){if(c.checked)n++});var e=document.getElementById('selCount');if(e)e.innerText=n+' of '+cks.length+' row(s) selected.'}
function selectAll(el){document.querySelectorAll('.rowck').forEach(function(c){c.checked=el.checked});updateSel()}
function filterTable(q){var qq=q.toLowerCase();document.querySelectorAll('#ptable tr').forEach(function(r){r.style.display=r.innerText.toLowerCase().includes(qq)?'':'none'})}
function pickPkg(name,price){document.getElementById('posPkg').value=name;document.getElementById('posPrice').innerText='UGX '+Number(price).toLocaleString();document.querySelectorAll('.pkgBtn').forEach(function(b){b.style.background='#1e293b'});event.currentTarget.style.background='#FF0000'}
function copyLink(){var e=document.getElementById('remoteLink');e.select();document.execCommand('copy');document.getElementById('copyMsg').innerText='Copied!'}
function fillRecipient(phone,name){document.getElementById('disPhone').value=phone;document.getElementById('disPayee').value=name;window.scrollTo(0,0)}
function copyScript(id,msgId){var e=document.getElementById(id);var t=document.createElement('textarea');t.value=e.innerText;document.body.appendChild(t);t.select();document.execCommand('copy');document.body.removeChild(t);document.getElementById(msgId).innerText='Copied! Paste in MikroTik Terminal';}
</script>"""

def render_super(c): return render_template_string(SUPER_BASE, content=c)
def cards(items): return "".join([f"<div class='card'><h3>{t}</h3><h2>{v}</h2><p>{s}</p></div>" for t,v,s in items])

def seller_sidebar(active=""):
    def a(path,label,key): return f"<a href='{path}' class='{'on' if active==key else ''}'>{label}</a>"
    sales="<div class='drop' onclick=\"tog('salesDrop')\">💰 Sales <span>▾</span></div><div id='salesDrop' style='display:none'><a href='/sales' style='padding-left:26px'>📊 Overview</a><a href='/sales/vouchers' style='padding-left:26px'>🎟 Voucher Sales</a><a href='/transactions' style='padding-left:26px'>💸 Transactions</a><a href='/sales/disbursements' style='padding-left:26px'>🧾 Disbursements</a></div>"
    users="<div class='drop' onclick=\"tog('usersDrop')\">👥 Users <span>▾</span></div><div id='usersDrop' style='display:none'><a href='/users/staff' style='padding-left:26px'>Staff</a><a href='/users/customers' style='padding-left:26px'>Customers</a><a href='/users/roles' style='padding-left:26px'>Roles</a></div>"
    floatm="<div class='drop' onclick=\"tog('floatDrop')\">💳 Float <span>▾</span></div><div id='floatDrop' style='display:none'><a href='/float' style='padding-left:26px'>💰 Float Balance</a><a href='/float/topup' style='padding-left:26px'>➕ Top Up Float</a><a href='/float/history' style='padding-left:26px'>📜 History</a></div>"
    sett="<div class='drop' onclick=\"tog('setDrop')\">⚙ Settings <span>▾</span></div><div id='setDrop' style='display:none'><a href='/settings' style='padding-left:26px'>👤 Profile</a><a href='/settings/general' style='padding-left:26px'>👤 General</a><a href='/settings/wifi' style='padding-left:26px'>📶 WiFi Settings</a><a href='/settings/routers' style='padding-left:26px'>📡 Routers</a><a href='/settings/captive' style='padding-left:26px'>🎨 Captive Templates</a><a href='/settings/sms' style='padding-left:26px'>💬 SMS</a><a href='/settings/payments' style='padding-left:26px'>💳 Payments</a><a href='/settings/gateways' style='padding-left:26px'>💳 Payment Gateways</a><a href='/settings/advanced' style='padding-left:26px'>🔧 Advanced</a></div>"
    return f"<div class='side'><div style='font-weight:bold;font-size:20px;margin-bottom:20px'>🔴 RONCOM <span style='color:#94a3b8;font-size:12px'>WiFi</span></div>{a('/dashboard','🏠 Dashboard','dash')}{a('/router','📡 Router','router')}{a('/router/script','🛠 MikroTik Auto-Fix','mikrotik')}{a('/analytics','📊 Usage Analytics','analytics')}{a('/support','🛟 Support Hub','support')}{sales}{floatm}{users}{a('/packages','📦 Packages','packages')}{a('/transactions','💸 Transactions','trans')}{a('/sales/disbursements','🧾 Disbursements','disb')}{a('/agent-pos','🏪 Agent PoS','pos')}{a('/vouchers','🎟 Vouchers','vouchers')}{a('/remote','🌐 Remote Access','remote')}{sett}<a href='/logout'>🚪 Logout</a></div>"

def seller_page(o,active,title,body):
    top=f"<div class='top'><div><h1 style='margin:0;font-size:22px'>{o['wifi_name'] or o['name']} WiFi</h1><small style='color:#94a3b8'>{o['email']}</small></div><div style='display:flex;gap:10px;align-items:center'><button onclick=\"tog('themeMenu');event.stopPropagation()\" style='background:#1e293b;border:1px solid #334155'>Theme</button><div onclick=\"tog('profileMenu');event.stopPropagation()\" style='width:40px;height:40px;border-radius:50%;background:#FF0000;display:flex;align-items:center;justify-content:center;font-weight:bold;cursor:pointer'>{o['name'][0].upper()}</div></div><div id='profileMenu' class='menu' style='position:absolute;right:0;top:60px;width:240px'><b>{o['name']}</b><br><small style='color:#94a3b8'>{o['email']}</small><a href='/account' style='display:block;padding:10px;color:white;text-decoration:none'>Manage account</a><a href='/logout' style='display:block;padding:10px;color:white;text-decoration:none'>Sign out</a></div><div id='themeMenu' class='menu' style='position:absolute;right:60px;top:60px;width:150px'><div style='padding:8px'>☀ Light</div><div style='padding:8px'>🌙 Dark</div><div style='padding:8px'>💻 System</div></div></div>"
    return f"<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>RONCOM</title>{SELLER_CSS}</head><body>{SELLER_JS}<div class='wrap'>{seller_sidebar(active)}<div class='main'>{top}<h1>{title}</h1>{body}</div></div></body></html>"

def auth(title,fields,btn,foot,err=""):
    return f"""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>
    *{{box-sizing:border-box}}body{{font-family:Arial;margin:0;background:#0f172a;color:#fff;min-height:100vh}}
    .logo{{padding:20px;font-size:32px;font-weight:900;color:#FF0000;text-shadow:0 0 20px rgba(255,0,0,.8)}}.logo span{{color:#fff}}
    .wrap{{max-width:430px;margin:10px auto;padding:22px;background:#1e293b;border:1px solid #334155;border-top:4px solid #FF0000;border-radius:16px;box-shadow:0 0 25px rgba(255,0,0,.35)}}
    h1{{text-align:center;font-size:24px}}label{{display:block;font-weight:700;margin:14px 0 6px;color:#cbd5e1}}
    input{{width:100%;padding:13px;border-radius:9px;border:1px solid #334155;background:#0f172a;color:#fff;box-sizing:border-box}}
    .btn{{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:9px;font-weight:900;margin-top:20px;cursor:pointer;box-shadow:0 0 15px rgba(255,0,0,.6)}}
    .err{{background:#E11D48;padding:12px;border-radius:9px;text-align:center}}a{{color:#FF8080}}p{{text-align:center;color:#94a3b8}}
    </style></head><body><div class='logo'>🔴 RON<span>COM</span></div><div class='wrap'><h1>{title}</h1>{('<div class=err>'+err+'</div>') if err else ''}<form method='post'>{fields}<button class='btn'>{btn}</button></form>{foot}<p style='font-size:12px;margin-top:15px'>© 2026 RONCOM • Fast • Cheap • Reliable</p></div></body></html>"""

# ---------------- PUBLIC / AUTH ----------------
@app.route('/')
def home():
    u=me()
    if u: return redirect('/super' if is_super(u) else '/dashboard')
    s=settings()
    return render_super(f"<div class='box'><h1 style='color:#FF0000'>RONCOM WiFi Billing</h1><p>MoMo {s['momo_pct']}% | Paper {s['paper_pct']}% | Agent {s['agent_pct']}% | SMS {s['sms_fee']}</p><a class='btn' href='/login'>Login</a> <a class='btn btn-dark' href='/hotspot'>Hotspot Login</a> <a class='btn btn-light' href='/register'>Register Reseller</a></div>")

@app.route('/register',methods=['GET','POST'])
def register():
    flds="".join([f"<label>{l}</label><input name='{n}' type='{t}' required placeholder='{p}'>" for l,n,t,p in [("Email","email","email","you@email.com"),("Full Name","name","text","John Doe"),("Phone","phone","text","0771234567"),("WiFi Name","wifi_name","text","JOHN-WIFI"),("Location","location","text","Kampala"),("Password","password","password","")]])
    if request.method=='POST':
        f=request.form; email=f['email'].strip().lower()
        if email==SUPER_EMAIL or db().execute("SELECT * FROM users WHERE email=? OR phone=?",(email,f['phone'])).fetchone():
            return auth("Create Reseller Account",flds,"Create Account","<p><a href='/login'>Login</a></p>","Email/phone already registered")
        d=db(); d.execute("INSERT INTO users(name,email,phone,wifi_name,location,password,role,created) VALUES(?,?,?,?,?,?,?,?)",
            (f['name'],email,f['phone'],f['wifi_name'],f['location'],h(f['password']),'reseller',today())); d.commit()
        oid=d.execute("SELECT id FROM users WHERE email=?",(email,)).fetchone()[0]
        seed_packages(oid); session['uid']=oid; audit(email,"register")
        return redirect('/dashboard')
    return auth("Create Reseller Account",flds,"Create Account","<p>Already have account? <a href='/login'>Login</a></p>")

@app.route('/login',methods=['GET','POST'])
def login():
    flds="<label>Email / Phone</label><input name='email' required><label>Password</label><input name='password' type='password' required>"
    if request.method=='POST':
        u=request.form['email'].strip().lower()
        o=db().execute("SELECT * FROM users WHERE (email=? OR phone=?) AND password=?",(u,u,h(request.form['password']))).fetchone()
        if o and o['status']=='active':
            session['uid']=o['id']; audit(o['email'],"login")
            return redirect('/super' if is_super(o) else '/dashboard')
        return auth("Welcome to RONCOM",flds,"Login","<p><a href='/register'>Create account</a></p>","Wrong login or suspended")
    return auth("Welcome to RONCOM",flds,"Login","<p>New reseller? <a href='/register'>Create account</a></p>")

@app.route('/logout')
def logout(): session.clear(); return redirect('/')

# ---------------- SELLER DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    o,r=guard_seller()
    if r: return r
    seed_packages(o['id']); d=db()
    tot=d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=?",(o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?",(o['id'],)).fetchone()[0]
    bal=balance(o['id']); online=d.execute("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1",(o['id'],)).fetchone()[0]
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 4",(o['id'],)).fetchall()
    sales="".join([f"<div style='display:flex;gap:10px;align-items:center;padding:10px 0;border-bottom:1px solid #334155'><div style='width:36px;height:36px;border-radius:50%;background:#334155;display:flex;align-items:center;justify-content:center'>👤</div><div style='flex:1'><b>{v['code']}</b><br><small style='color:#94a3b8'>{v['package']} • {v['created'] or ''}</small></div><b style='color:#FF0000'>+UGX {v['price']:,}</b></div>" for v in vs]) or "<p style='color:#94a3b8'>No sales yet.</p>"
    bars="".join([f"<div class='bar' style='height:{x*3}px'></div>" for x in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    body=f"""<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:15px 0'>
    <div class='card red-top'><p style='color:#94a3b8'>Net Sales</p><h2>UGX {tot:,}</h2><small>{cnt} Vouchers</small></div>
    <div class='card red-top'><p style='color:#94a3b8'>Voucher Sales</p><h2>UGX {tot:,}</h2><small>All sales</small></div>
    <div class='card red-top'><p style='color:#94a3b8'>Balance / Float</p><h2>UGX {bal:,}</h2><small>After fees & withdrawals</small></div>
    <div class='card red-top'><p style='color:#94a3b8'>System Insights</p><b>{online}</b> Active &nbsp; <b>32%</b> CPU</div></div>
    <div style='display:grid;grid-template-columns:1.5fr 1fr;gap:12px'><div class='card'><h2 style='margin:0'>Overview</h2><div style='display:flex;gap:8px;align-items:flex-end;height:160px;margin-top:20px'>{bars}</div></div>
    <div class='card'><h2 style='margin:0'>Recent Sales</h2>{sales}</div></div><br>
    <a href='/packages'><button>Manage Packages</button></a> <a href='/vouchers'><button style='background:#1e293b;border:1px solid #334155'>Vouchers</button></a> <a href='/sales/disbursements'><button style='background:#1e293b;border:1px solid #334155'>💸 Withdraw</button></a>"""
    return seller_page(o,'dash','Dashboard',body)

@app.route('/account')
def account():
    o,r=guard_seller()
    if r: return r
    return seller_page(o,'',"Account",f"<div class='card'><p><b>Name:</b> {o['name']}</p><p><b>Email:</b> {o['email']}</p><p><b>WiFi:</b> {o['wifi_name']}</p><p><b>Phone:</b> {o['phone']}</p><a href='/settings'><button>Edit Profile</button></a></div>")

@app.route('/packages',methods=['GET','POST'])
def packages():
    o,r=guard_seller()
    if r: return r
    seed_packages(o['id']); d=db()
    if request.method=='POST':
        dur=f"{request.form.get('dur_num','0')} {request.form.get('dur_unit','Hours')}"
        d.execute("INSERT INTO packages(owner_id,name,price,duration) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['price'],dur)); d.commit(); return redirect('/packages')
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?",(o['id'],)).fetchall()
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td><b>{p['name']}</b></td><td>UGX {p['price']:,}</td><td>{p['duration']}</td><td>UGX {p['commission']}</td><td>{p['speed']}</td><td>{p['data_limit']}</td><td><label class='sw'><input type='checkbox' {'checked' if p['active'] else ''}><span></span></label></td><td><a href='/package/delete/{p['id']}' style='color:#f87171'>Delete</a></td></tr>" for p in ps])
    popup="""<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:999;overflow-y:auto'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><h2 style='text-align:center'>Create Hotspot Package</h2><form method='POST'><p>Package Name</p><input name='name' required><p>Duration</p><div style='display:flex;gap:10px'><input name='dur_num' type='number' value='0'><select name='dur_unit' style='width:130px'><option>Hours</option><option>Days</option><option>Weeks</option><option>Months</option></select></div><p>Price</p><input name='price' type='number' min='500' max='400000' required><small style='color:#94a3b8'>Min UGX 500 • Max UGX 400,000</small><br><br><button style='width:100%;padding:14px'>Create Package</button></form></div></div>"""
    body=f"<p style='color:#94a3b8'>Hotspot packages and PPPoE plans.</p><div style='display:flex;gap:10px;margin:15px 0'><input placeholder='Filter packages...' style='flex:1' onkeyup='filterTable(this.value)'><button onclick=\"document.getElementById('addForm').style.display='block'\">+ Create Package</button></div><table><thead><tr><th></th><th>Package</th><th>Price</th><th>Duration</th><th>Commission</th><th>Speed</th><th>Data</th><th>Status</th><th></th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(ps)} row(s) selected.</p>{popup}"
    return seller_page(o,'packages','Manage Packages',body)

@app.route('/package/delete/<int:id>')
def delete_package(id):
    o,r=guard_seller()
    if r: return r
    db().execute("DELETE FROM packages WHERE id=? AND owner_id=?",(id,o['id'])); db().commit(); return redirect('/packages')

@app.route('/vouchers',methods=['GET','POST'])
def vouchers():
    o,r=guard_seller()
    if r: return r
    seed_packages(o['id']); d=db()
    if request.method=='POST':
        pkg=request.form.get('package','DAILY'); name=pkg.split(' - ')[0]
        qty=min(int(request.form.get('qty',10) or 10),500); length=int(request.form.get('length',6)); fmt=request.form.get('format','lower'); kind=request.form.get('type','Paper')
        pr=d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?",(name,o['id'])).fetchone()
        chars='123456789' if fmt=='numbers' else 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789' if fmt=='upper' else 'abcdefghjkmnpqrstuvwxyz23456789' if fmt=='lower' else 'abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'
        for _ in range(qty):
            record_sale(o['id'],''.join(random.choices(chars,k=length)),name,pr['price'] if pr else 1000,kind)
        return redirect('/vouchers')
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 300",(o['id'],)).fetchall()
    ps=d.execute("SELECT * FROM packages WHERE owner_id=?",(o['id'],)).fetchall()
    rows="".join([f"<tr><td><input type='checkbox' class='rowck' style='width:auto' onclick='updateSel()'></td><td style='color:#22c55e;font-weight:bold'>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td><td>{v['type']}</td><td><span class='badge-grey'>{v['status'].upper()}</span></td><td>{v['created'] or ''}</td></tr>" for v in vs])
    opts="".join([f"<option>{p['name']} - {p['price']}</option>" for p in ps])
    popup=f"""<div id='addForm' style='display:none;position:fixed;inset:0;background:rgba(0,0,0,.7);z-index:999'><div style='background:#0f172a;max-width:480px;margin:20px auto;border-radius:16px;padding:20px'><h2 style='text-align:center'>Generate Vouchers</h2><form method='POST'><p>Format</p><select name='format'><option value='lower'>Lowercase (0-9a-z)</option><option value='upper'>Uppercase</option><option value='numbers'>Numbers only</option><option value='both'>Mixed</option></select><p>Quantity</p><input name='qty' type='number' value='10' min='1' max='500'><p>Package</p><select name='package'>{opts}</select><p>Sale Type (fee)</p><select name='type'><option>Paper</option><option>Mobile Money</option><option>Agent</option></select><p>Code Length</p><select name='length'><option>6</option><option>8</option><option>10</option><option>12</option></select><br><button style='width:100%'>Generate</button></form></div></div>"""
    body=f"<div style='display:flex;gap:10px;margin-bottom:15px'><input placeholder='Search...' style='flex:1' onkeyup='filterTable(this.value)'><button onclick=\"document.getElementById('addForm').style.display='block'\">Generate</button></div><table><thead><tr><th></th><th>Code</th><th>Package</th><th>Price</th><th>Type</th><th>Status</th><th>Created</th></tr></thead><tbody id='ptable'>{rows}</tbody></table><p id='selCount'>0 of {len(vs)} row(s) selected.</p>{popup}"
    return seller_page(o,'vouchers','Vouchers',body)

@app.route('/agent-pos',methods=['GET','POST'])
def agent_pos():
    o,r=guard_seller()
    if r: return r
    seed_packages(o['id']); d=db(); sold=""
    if request.method=='POST':
        name=request.form.get('package','DAILY'); pkg=d.execute("SELECT * FROM packages WHERE name=? AND owner_id=?",(name,o['id'])).fetchone()
        price=pkg['price'] if pkg else 1000; code=''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789',k=8))
        record_sale(o['id'],code,name,price,'Agent')
        sold=f"<div style='background:#22c55e;padding:18px;border-radius:12px;text-align:center;margin-bottom:15px'><h2>✅ SOLD!</h2><h1 style='font-size:42px;letter-spacing:6px'>{code}</h1><p>{name} • UGX {price:,} • {request.form.get('phone','')}</p></div>"
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?",(o['id'],)).fetchall()
    btns="".join([f"<button type='button' class='pkgBtn' onclick=\"pickPkg('{p['name']}',{p['price']})\" style='background:#1e293b;border:1px solid #334155;text-align:left;padding:14px'><b>{p['name']}</b><br><span style='color:#FF0000;font-size:18px'>UGX {p['price']:,}</span><br><small>{p['duration']}</small></button>" for p in pkgs])
    vs=d.execute("SELECT * FROM vouchers WHERE owner_id=? AND type='Agent' ORDER BY id DESC LIMIT 8",(o['id'],)).fetchall()
    rows="".join([f"<tr><td style='color:#FF0000'>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td><td>{v['created']}</td></tr>" for v in vs]) or "<tr><td colspan='4'>No agent sales yet</td></tr>"
    body=f"""{sold}<div class='card red-top'><p style='color:#94a3b8'>Float Balance</p><h2>UGX {balance(o['id']):,}</h2></div><br>
    <div style='display:grid;grid-template-columns:1.2fr 1fr;gap:12px'><div class='card'><h2>🏪 Sell Voucher</h2><div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>{btns}</div>
    <form method='POST'><input type='hidden' name='package' id='posPkg' value='{pkgs[0]['name'] if pkgs else 'DAILY'}'><p>Customer Phone</p><input name='phone' required placeholder='+256...'><p>Payment</p><select name='payment'><option>Cash</option><option>MTN Mobile Money</option><option>Airtel Money</option></select><p>Price: <b id='posPrice' style='color:#FF0000'>UGX {pkgs[0]['price'] if pkgs else 0:,}</b></p><button style='width:100%;padding:16px'>💰 SELL NOW</button></form></div>
    <div class='card'><h2>Recent Agent Sales</h2><table>{rows}</table></div></div>"""
    return seller_page(o,'pos','Agent PoS',body)

def seller_tx_table(o,title,rows_html,cols):
    return seller_page(o,'sales',title,f"<div class='card'><input placeholder='Search...' onkeyup='filterTable(this.value)'><table><thead><tr>{''.join(f'<th>{c}</th>' for c in cols)}</tr></thead><tbody id='ptable'>{rows_html}</tbody></table></div>")

@app.route('/sales')
def sales():
    o,r=guard_seller()
    if r: return r
    d=db(); tot=d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=?",(o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?",(o['id'],)).fetchone()[0]
    bars="".join([f"<div class='bar' style='height:{x*3}px'></div>" for x in [5,8,6,5,7,10,35,22,45,48,55,38,42]])
    body=f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px'><div class='card red-top'><p>Net Sales</p><h2>UGX {tot:,}</h2><small>{cnt} vouchers</small></div><div class='card red-top'><p>Balance</p><h2>UGX {balance(o['id']):,}</h2></div></div><br><div class='card'><h2>Sales Overview</h2><div style='display:flex;gap:8px;align-items:flex-end;height:160px'>{bars}</div></div><br><a href='/sales/vouchers'><button>Voucher Sales</button></a> <a href='/transactions'><button>Transactions</button></a> <a href='/sales/disbursements'><button>Disbursements</button></a>"
    return seller_page(o,'sales','Sales Overview',body)

@app.route('/sales/vouchers')
def sales_vouchers():
    o,r=guard_seller()
    if r: return r
    vs=db().execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()
    rows="".join([f"<tr><td style='color:#FF0000;font-weight:bold'>{v['code']}</td><td>{v['package']}</td><td>UGX {v['price']:,}</td><td>{v['type']}</td><td>{v['created']}</td><td><span class='badge'>{v['status'].upper()}</span></td></tr>" for v in vs])
    return seller_tx_table(o,'Voucher Sales',rows,["Code","Package","Amount","Type","Date","Status"])

@app.route('/transactions')
def transactions():
    o,r=guard_seller()
    if r: return r
    ts=db().execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['description']}</td><td style='color:#FF0000'>+UGX {t['amount']:,}</td><td>UGX {t['fee']:,}</td><td>UGX {t['net']:,}</td><td>{t['type']}</td></tr>" for t in ts])
    return seller_tx_table(o,'Transactions',rows,["Date","Description","Amount","Fee","You Get","Type"])

@app.route('/sales/disbursements',methods=['GET','POST'])
def sales_disbursements():
    o,r=guard_seller()
    if r: return r
    d=db(); bal=balance(o['id']); msg=""
    if request.method=='POST':
        amt=int(request.form.get('amount',0) or 0); phone=request.form.get('phone','').strip(); payee=request.form.get('payee',o['name']); method=request.form.get('method','MTN Mobile Money')
        if amt<=0 or amt>bal or not phone:
            msg=f"<p style='background:#FF0000;padding:12px;border-radius:8px'>❌ Invalid amount. Available UGX {bal:,}</p>"
        else:
            d.execute("INSERT INTO disbursements(owner_id,phone,payee,amount,method,status,created_at) VALUES(?,?,?,?,?,?,?)",(o['id'],phone,payee,amt,method,'COMPLETED',now()))
            d.execute("INSERT INTO payouts(owner_id,phone,payee,amount,method,status,created) VALUES(?,?,?,?,?,?,?)",(o['id'],phone,payee,amt,method,'PENDING',now()))
            d.commit(); return redirect('/sales/disbursements?success=1')
    if request.args.get('success'): msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Withdrawal recorded, sent to Super for approval.</p>"
    ds=d.execute("SELECT * FROM disbursements WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{x['created_at']}</td><td>{x['phone']}</td><td><b>{x['payee']}</b><br><small>{x['method']}</small></td><td style='color:#f87171'>-UGX {x['amount']:,}</td><td><span class='badge-green'>{x['status']}</span></td><td><button onclick=\"fillRecipient('{x['phone']}','{x['payee']}')\">Repeat</button></td></tr>" for x in ds]) or "<tr><td colspan='6'>No disbursements yet</td></tr>"
    body=f"""{msg}<h2>UGX {bal:,} 🇺🇬</h2><small>Available balance</small>
    <div class='card red-top' style='margin-top:15px'><h2>💸 Disburse / Withdraw</h2><form method='POST'><p>Payee</p><input id='disPayee' name='payee' value='{o['name']}' required><p>Phone</p><input id='disPhone' name='phone' required placeholder='+256...'><p>Amount (max {bal:,})</p><input name='amount' type='number' min='1000' max='{bal}' required><p>Method</p><select name='method'><option>MTN Mobile Money</option><option>Airtel Money</option><option>Bank Transfer</option><option>Cash</option></select><br><button style='width:100%;padding:14px'>Confirm Disbursement</button></form></div>
    <br><div class='card'><h2>Disbursements</h2><table><thead><tr><th>Date</th><th>Phone</th><th>Payee</th><th>Amount</th><th>Status</th><th></th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return seller_page(o,'disb','Disbursements',body)

@app.route('/float')
def float_balance():
    o,r=guard_seller()
    if r: return r
    body=f"<div class='card red-top'><p>Float Balance</p><h2 style='color:#FF0000'>UGX {balance(o['id']):,}</h2></div><br><a href='/float/topup'><button>➕ Top Up</button></a> <a href='/sales/disbursements'><button>💸 Withdraw</button></a> <a href='/float/history'><button>History</button></a>"
    return seller_page(o,'float','Float Balance',body)

@app.route('/float/topup',methods=['GET','POST'])
def float_topup():
    o,r=guard_seller()
    if r: return r
    msg=""
    if request.method=='POST':
        amt=int(request.form.get('amount',0) or 0)
        db().execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",(o['id'],amt,0,amt,'TopUp',f"Float topup {request.form.get('method','')}",now())); db().commit()
        msg=f"<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Float topped up UGX {amt:,} (demo)</p>"
    body=f"{msg}<div class='card'><h2>Top Up Float</h2><p>Balance: UGX {balance(o['id']):,}</p><form method='POST'><input name='amount' type='number' min='1000' required placeholder='50000'><select name='method'><option>MTN Mobile Money</option><option>Airtel Money</option><option>Bank Transfer</option></select><input name='phone' required placeholder='+256...'><button style='width:100%;padding:14px'>Top Up Now</button></form></div>"
    return seller_page(o,'float','Top Up Float',body)

@app.route('/float/history')
def float_history():
    o,r=guard_seller()
    if r: return r
    ts=db().execute("SELECT * FROM transactions WHERE owner_id=? ORDER BY id DESC LIMIT 50",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td style='color:#FF0000'>+UGX {t['net']:,}</td><td>{t['description']}</td><td><span class='badge-green'>COMPLETED</span></td></tr>" for t in ts])
    return seller_tx_table(o,'Float History',rows,["Date","Amount","Description","Status"])

@app.route('/users')
def users_redirect(): return redirect('/users/customers')

@app.route('/users/customers',methods=['GET','POST'])
def users_customers():
    o,r=guard_seller()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO customers(owner_id,name,phone,plan) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['phone'],request.form.get('package','DAILY'))); d.commit(); return redirect('/users/customers')
    cs=d.execute("SELECT * FROM customers WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()
    rows="".join([f"<tr><td><b>{c['name']}</b><br><small>{c['phone']}</small></td><td>{c['plan']}</td><td>{c['status']}</td></tr>" for c in cs]) or "<tr><td colspan='3'>No customers yet</td></tr>"
    body=f"<div class='card'><h2>New Customer</h2><form method='POST'><input name='name' required placeholder='Name'><input name='phone' required placeholder='+256...'><select name='package'><option>DAILY</option><option>WEEKLY</option><option>3-HOURS</option></select><button>Create</button></form></div><br><div class='card'><input placeholder='Search...' onkeyup='filterTable(this.value)'><table><thead><tr><th>Name</th><th>Plan</th><th>Status</th></tr></thead><tbody id='ptable'>{rows}</tbody></table></div>"
    return seller_page(o,'users','Customers',body)

@app.route('/users/staff',methods=['GET','POST'])
def users_staff():
    o,r=guard_seller()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO staff(owner_id,name,email,role) VALUES(?,?,?,?)",(o['id'],request.form['name'],request.form['email'],request.form['role'])); d.commit(); return redirect('/users/staff')
    ss=d.execute("SELECT * FROM staff WHERE owner_id=?",(o['id'],)).fetchall()
    rows=f"<tr><td><b>{o['name']}</b><br><small>{o['email']}</small></td><td>Owner</td></tr>"+"".join([f"<tr><td><b>{s['name']}</b><br><small>{s['email']}</small></td><td>{s['role']}</td></tr>" for s in ss])
    body=f"<div class='card'><h2>Add Staff</h2><form method='POST'><input name='name' required><input name='email' required><select name='role'><option>Agent</option><option>Admin</option><option>Customer Support</option></select><button>Add</button></form></div><br><div class='card'><table>{rows}</table></div>"
    return seller_page(o,'users','Staff',body)

@app.route('/users/roles')
def users_roles():
    o,r=guard_seller()
    if r: return r
    rows="".join([f"<tr><td>{n}</td><td>{desc}</td></tr>" for n,desc in [("Owner","Full access"),("Hotspot Admin","Manage packages/vouchers"),("Agent","Sell vouchers only"),("Customer Support","Tickets"),("Customer","Buy/connect")]])
    return seller_page(o,'users','Role Management',f"<div class='card'><table>{rows}</table></div>")

@app.route('/router',methods=['GET','POST'])
def router():
    o,r=guard_seller()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO routers(owner_id,name,ip,type,created) VALUES(?,?,?,?,?)",(o['id'],request.form['name'],request.form['ip'],request.form['type'],now())); d.commit(); return redirect('/router')
    rs=d.execute("SELECT * FROM routers WHERE owner_id=?",(o['id'],)).fetchall()
    online=d.execute("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1",(o['id'],)).fetchone()[0]
    rows="".join([f"<tr><td>{x['name']}</td><td>{x['ip']}</td><td>{x['type']}</td><td><span class='badge-green'>{x['status'].upper()}</span></td></tr>" for x in rs]) or "<tr><td>Main Router</td><td>192.168.88.1</td><td>MikroTik</td><td><span class='badge-green'>ONLINE</span></td></tr>"
    body=f"<div class='card red-top'><p>Connected Users</p><h2>{online}</h2></div><br><div class='card'><h2>📡 Routers</h2><table>{rows}</table><br><form method='POST'><input name='name' required placeholder='Router name'><input name='ip' required placeholder='192.168.88.1'><select name='type'><option>MikroTik</option><option>Ruijie</option><option>Other</option></select><button>Add Router</button></form><br><a href='/router/script'><button>🛠 Auto-Fix Script</button></a></div>"
    return seller_page(o,'router','Router',body)

@app.route('/router/script')
def router_script():
    o,r=guard_seller()
    if r: return r
    setup="""# RONCOM MikroTik Setup
/interface bridge add name=bridge-hotspot
/ip address add address=192.168.88.1/24 interface=bridge-hotspot
/ip pool add name=roncom-pool ranges=192.168.88.10-192.168.88.200
/ip dhcp-server add name=roncom-dhcp interface=bridge-hotspot address-pool=roncom-pool disabled=no
/ip dhcp-server network add address=192.168.88.0/24 gateway=192.168.88.1 dns-server=8.8.8.8,1.1.1.1
/ip hotspot profile add name=roncom-profile hotspot-address=192.168.88.1 login-by=http-chap,http-pap
/ip hotspot add name=roncom-hotspot interface=bridge-hotspot address-pool=roncom-pool profile=roncom-profile disabled=no
/ip hotspot user profile add name="DAILY" session-timeout=1d rate-limit="10M/10M" shared-users=1
/ip hotspot user profile add name="WEEKLY" session-timeout=7d rate-limit="10M/10M" shared-users=1
/ip firewall nat add chain=srcnat out-interface=ether1 action=masquerade
/user add name=roncom-api password=Roncom123! group=full
/ip service set api disabled=no port=8728"""
    fix="""# RONCOM Auto-Fix
:do { /interface bridge add name=bridge-hotspot } on-error={}
:do { /ip dhcp-server set [find name=roncom-dhcp] disabled=no } on-error={}
:do { /ip hotspot set [find name=roncom-hotspot] disabled=no } on-error={}
 /ip dns set servers=8.8.8.8,1.1.1.1 allow-remote-requests=yes
 /ip hotspot active remove [find]
:put "RONCOM Auto-Fix DONE" """
    body=f"<div class='card red-top'><h2>🛠 Auto-Fix</h2><button onclick=\"copyScript('fixScript','fixMsg')\">📋 Copy</button><p id='fixMsg'></p><pre id='fixScript'>{fix}</pre></div><br><div class='card'><h2>📡 Setup (new router)</h2><button onclick=\"copyScript('setupScript','setupMsg')\">📋 Copy</button><p id='setupMsg'></p><pre id='setupScript'>{setup}</pre></div><p style='color:#94a3b8'>Winbox → New Terminal → Paste → Enter</p>"
    return seller_page(o,'mikrotik','MikroTik Auto-Fix',body)

@app.route('/analytics')
def analytics():
    o,r=guard_seller()
    if r: return r
    d=db(); tot=d.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE owner_id=?",(o['id'],)).fetchone()[0]
    cnt=d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?",(o['id'],)).fetchone()[0]
    bars="".join([f"<div style='display:flex;flex-direction:column;align-items:center'><div class='bar' style='height:{x*3}px'></div><small>{day}</small></div>" for x,day in [(12,'Mon'),(18,'Tue'),(15,'Wed'),(28,'Thu'),(35,'Fri'),(52,'Sat'),(48,'Sun')]])
    body=f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px'><div class='card red-top'><p>Revenue</p><h2>UGX {tot:,}</h2></div><div class='card red-top'><p>Vouchers</p><h2>{cnt}</h2></div><div class='card red-top'><p>Peak Hour</p><h2>7-9 PM</h2></div></div><br><div class='card'><h2>Data Usage</h2><div style='display:flex;gap:18px;align-items:flex-end;height:170px;justify-content:space-between'>{bars}</div></div>"
    return seller_page(o,'analytics','Usage Analytics',body)

@app.route('/support',methods=['GET','POST'])
def support():
    o,r=guard_seller()
    if r: return r
    d=db()
    if request.method=='POST':
        d.execute("INSERT INTO tickets(owner_id,subject,customer,priority,message,created) VALUES(?,?,?,?,?,?)",(o['id'],request.form['subject'],request.form['name'],request.form['priority'],request.form['message'],now())); d.commit(); return redirect('/support')
    ts=d.execute("SELECT * FROM tickets WHERE owner_id=? ORDER BY id DESC",(o['id'],)).fetchall()
    rows="".join([f"<tr><td>#T-{t['id']}</td><td>{t['subject']}</td><td>{t['customer']}</td><td>{t['priority']}</td><td><span class='badge'>{t['status']}</span></td><td>{t['created']}</td></tr>" for t in ts]) or "<tr><td colspan='6'>No tickets</td></tr>"
    body=f"<div class='card'><h2>New Ticket</h2><form method='POST'><input name='name' required placeholder='Customer'><input name='subject' required placeholder='Subject'><select name='priority'><option>Low</option><option selected>Medium</option><option>High</option></select><textarea name='message' required></textarea><button>Create Ticket</button></form></div><br><div class='card'><table><thead><tr><th>ID</th><th>Subject</th><th>Customer</th><th>Priority</th><th>Status</th><th>Time</th></tr></thead><tbody>{rows}</tbody></table></div>"
    return seller_page(o,'support','Support Hub',body)

@app.route('/remote')
def remote():
    o,r=guard_seller()
    if r: return r
    link=f"{request.host_url}hotspot?wifi={o['wifi_name']}"
    body=f"<div class='card red-top'><h2>🔗 Your Hotspot Link</h2><div style='display:flex;gap:10px'><input id='remoteLink' value='{link}' readonly style='flex:1'><button onclick='copyLink()'>📋 Copy</button></div><p id='copyMsg' style='color:#22c55e'></p></div><br><div class='card'><p>Open on any phone, login, sell vouchers from anywhere.</p></div>"
    return seller_page(o,'remote','Remote Access',body)

@app.route('/settings',methods=['GET','POST'])
def settings_profile():
    o,r=guard_seller()
    if r: return r
    msg=""
    if request.method=='POST':
        d=db(); pwd=request.form.get('password','')
        if pwd: d.execute("UPDATE users SET name=?,email=?,phone=?,wifi_name=?,location=?,password=? WHERE id=?",(request.form['name'],request.form['email'],request.form['phone'],request.form['wifi_name'],request.form['location'],h(pwd),o['id']))
        else: d.execute("UPDATE users SET name=?,email=?,phone=?,wifi_name=?,location=? WHERE id=?",(request.form['name'],request.form['email'],request.form['phone'],request.form['wifi_name'],request.form['location'],o['id']))
        d.commit(); msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Profile saved</p>"; o=me()
    body=f"{msg}<div class='card'><h2>Edit Profile</h2><form method='POST'><p>Name</p><input name='name' value='{o['name']}'><p>Email</p><input name='email' value='{o['email']}'><p>Phone</p><input name='phone' value='{o['phone']}'><p>WiFi Name</p><input name='wifi_name' value='{o['wifi_name']}'><p>Location</p><input name='location' value='{o['location']}'><p>New Password</p><input name='password' type='password'><button style='width:100%;padding:14px'>Save Profile</button></form></div>"
    return seller_page(o,'settings','Profile Settings',body)

@app.route('/settings/<page>',methods=['GET','POST'])
def settings_sub(page):
    o,r=guard_seller()
    if r: return r
    fields={'general':['Business Name','SSID','Timezone','Currency','Support Phone'],
            'wifi':['Hotspot Name (SSID)','Welcome Message','Login Method','Session Timeout'],
            'routers':['Router Name','Router IP','Router Type','API Username','API Password','API Port'],
            'captive':['Template','Logo Text','Welcome Message','Login Method'],
            'sms':['SMS Provider','API Key','Sender ID','Voucher Template'],
            'payments':['MTN Number','Airtel Number','Bank Account','Agent Commission %','Auto Withdraw'],
            'gateways':['MTN MoMo Number','MTN API Key','Airtel Number','Airtel API Key','Flutterwave Public Key','Flutterwave Secret Key'],
            'advanced':['Agent Commission %','Auto Disconnect','Session Timeout']}.get(page)
    if not fields: abort(404)
    msg=""
    if request.method=='POST':
        for i in range(len(fields)): setkv(f"{o['id']}:{page}:{i}",request.form.get(f'f{i}',''))
        msg="<p style='background:#22c55e;padding:12px;border-radius:8px'>✅ Saved</p>"
    inputs="".join([f"<p>{f}</p><input name='f{i}' value='{kv(str(o['id'])+':'+page+':'+str(i))}'>" for i,f in enumerate(fields)])
    return seller_page(o,'settings',page.title()+" Settings",f"{msg}<div class='card red-top'><form method='POST'>{inputs}<br><button style='width:100%;padding:14px'>Save {page.title()}</button></form></div>")

# ---------------- SUPER ADMIN ----------------
@app.route('/super')
@app.route('/super-dashboard')
def super_home():
    u,r=guard_super()
    if r: return r
    d=db(); s=settings(); tot=lambda q: d.execute(q).fetchone()[0]
    recent=d.execute("SELECT t.*,u.wifi_name FROM transactions t JOIN users u ON t.owner_id=u.id ORDER BY t.id DESC LIMIT 8").fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['wifi_name']}</td><td>{t['description']}</td><td>{t['amount']:,}</td><td style='color:#FF0000'><b>{t['fee']:,}</b></td></tr>" for t in recent])
    return render_super(f"<h2>Super Admin Overview</h2><p style='color:#94a3b8'>MoMo {s['momo_pct']}% Paper {s['paper_pct']}% Agent {s['agent_pct']}% SMS {s['sms_fee']}</p>"+cards([("Today Sales",f"UGX {d.execute('SELECT COALESCE(SUM(amount),0) FROM transactions WHERE created LIKE ?',(today()+'%',)).fetchone()[0]:,}","all resellers"),("Fees Earned",f"UGX {tot('SELECT COALESCE(SUM(fee),0) FROM transactions'):,}","total"),("Resellers",tot("SELECT COUNT(*) FROM users WHERE role='reseller'"),"wifi owners"),("Online Now",tot("SELECT COUNT(*) FROM sessions WHERE online=1"),"online"),("Pending Payouts",tot("SELECT COUNT(*) FROM payouts WHERE status='PENDING'"),"need approval"),("Open Tickets",tot("SELECT COUNT(*) FROM tickets WHERE status='OPEN'"),"support")])+f"<div class='box'><h3>Recent Transactions</h3><table><tr><th>Date</th><th>WiFi</th><th>Description</th><th>Amount</th><th>Your Fee</th></tr>{rows}</table></div>")

@app.route('/super/resellers')
def super_resellers():
    u,r=guard_super()
    if r: return r
    q=request.args.get('q',''); data=db().execute("SELECT * FROM users WHERE role='reseller' AND (name LIKE ? OR wifi_name LIKE ? OR email LIKE ?) ORDER BY id DESC",(f'%{q}%',)*3).fetchall()
    rows=""
    for x in data:
        fees=db().execute("SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?",(x['id'],)).fetchone()[0]
        rows+=f"<tr><td><b>{x['name']}</b><br>{x['email']}</td><td>{x['wifi_name']}<br>{x['location']}</td><td>{x['phone']}</td><td>UGX {fees:,}</td><td><span class='badge {'red' if x['status']!='active' else ''}'>{x['status']}</span></td><td><a class='btn' href='/super/reseller/{x['id']}'>View</a></td></tr>"
    return render_super(f"<div class='box'><h2>WiFi Resellers ({len(data)})</h2><form><input name='q' value='{q}' placeholder='Search'><button class='btn'>Search</button></form><table><tr><th>Reseller</th><th>WiFi</th><th>Phone</th><th>Fees Paid</th><th>Status</th><th></th></tr>{rows}</table></div>")

@app.route('/super/reseller/<int:id>')
def super_reseller(id):
    u,r=guard_super()
    if r: return r
    d=db(); x=d.execute("SELECT * FROM users WHERE id=?",(id,)).fetchone()
    if not x: abort(404)
    q=lambda sql: d.execute(sql,(id,)).fetchone()[0]
    return render_super(f"<div class='box'><h2>{x['name']} - {x['wifi_name']}</h2><p>{x['email']} | {x['phone']} | {x['location']} | {x['status']}</p>"+cards([("Vouchers",q("SELECT COUNT(*) FROM vouchers WHERE owner_id=?"),""),("Your Fees",f"UGX {q('SELECT COALESCE(SUM(fee),0) FROM transactions WHERE owner_id=?'):,}",""),("Their Revenue",f"UGX {q('SELECT COALESCE(SUM(net),0) FROM transactions WHERE owner_id=?'):,}",""),("Online",q("SELECT COUNT(*) FROM sessions WHERE owner_id=? AND online=1"),"")])+f"<br><a class='btn' style='background:#E11D48' href='/super/reseller/{id}/suspend'>Suspend</a> <a class='btn btn-green' href='/super/reseller/{id}/activate'>Activate</a> <a class='btn btn-dark' href='/super/reseller/{id}/reset'>Reset 1234</a> <a class='btn' style='background:#E11D48' href='/super/reseller/{id}/delete'>Delete</a></div>")

@app.route('/super/reseller/<int:id>/<action>')
def super_reseller_action(id,action):
    u,r=guard_super()
    if r: return r
    d=db()
    if action=='delete':
        for t in ["vouchers","customers","sessions","packages","transactions","payouts","disbursements","routers","tickets","staff"]:
            d.execute(f"DELETE FROM {t} WHERE owner_id=?",(id,))
        d.execute("DELETE FROM users WHERE id=?",(id,)); d.commit(); return redirect('/super/resellers')
    if action in ('suspend','activate'): d.execute("UPDATE users SET status=? WHERE id=?",('suspended' if action=='suspend' else 'active',id))
    if action=='reset': d.execute("UPDATE users SET password=? WHERE id=?",(h('1234'),id))
    d.commit(); audit(u['email'],f"reseller {id} {action}"); return redirect(f'/super/reseller/{id}')

def super_table(title,sql,cols):
    u,r=guard_super()
    if r: return r
    data=db().execute(sql).fetchall()
    rows="".join(["<tr>"+"".join([f"<td>{x[c]}</td>" for c in cols])+"</tr>" for x in data])
    return render_super(f"<div class='box'><h2>{title}</h2><table><tr>{''.join(f'<th>{c}</th>' for c in cols)}</tr>{rows}</table></div>")

@app.route('/super/vouchers')
def super_vouchers(): return super_table("All Vouchers","SELECT v.code,u.wifi_name,v.package,v.price,v.type,v.fee,v.status,v.created FROM vouchers v JOIN users u ON v.owner_id=u.id ORDER BY v.id DESC LIMIT 200",["code","wifi_name","package","price","type","fee","status","created"])
@app.route('/super/transactions')
def super_tx(): return super_table("All Transactions","SELECT t.created,u.wifi_name,t.description,t.amount,t.fee,t.net FROM transactions t JOIN users u ON t.owner_id=u.id ORDER BY t.id DESC LIMIT 200",["created","wifi_name","description","amount","fee","net"])
@app.route('/super/online')
def super_online(): return super_table("All Online Users","SELECT u.wifi_name,s.voucher_code,s.username,s.user_ip,s.data_mb,s.started FROM sessions s JOIN users u ON s.owner_id=u.id WHERE s.online=1",["wifi_name","voucher_code","username","user_ip","data_mb","started"])
@app.route('/super/routers')
def super_routers(): return super_table("All Routers","SELECT r.name,u.wifi_name,r.ip,r.type,r.status FROM routers r JOIN users u ON r.owner_id=u.id",["name","wifi_name","ip","type","status"])
@app.route('/super/packages')
def super_packages(): return super_table("Package Templates","SELECT p.name,u.wifi_name,p.price,p.duration,p.speed,p.type FROM packages p JOIN users u ON p.owner_id=u.id",["name","wifi_name","price","duration","speed","type"])
@app.route('/super/support')
def super_support(): return super_table("All Support Tickets","SELECT t.id,u.wifi_name,t.subject,t.customer,t.priority,t.status,t.created FROM tickets t JOIN users u ON t.owner_id=u.id ORDER BY t.id DESC",["id","wifi_name","subject","customer","priority","status","created"])
@app.route('/super/audit')
def super_audit(): return super_table("Audit Logs","SELECT created,actor,action FROM audit ORDER BY id DESC LIMIT 200",["created","actor","action"])

@app.route('/super/revenue')
def super_revenue():
    u,r=guard_super()
    if r: return r
    date=request.args.get('date',''); ts=db().execute("SELECT t.*,u.wifi_name FROM transactions t JOIN users u ON t.owner_id=u.id WHERE t.created LIKE ? ORDER BY t.id DESC",(date+'%',)).fetchall()
    rows="".join([f"<tr><td>{t['created']}</td><td>{t['wifi_name']}</td><td>{t['amount']:,}</td><td><b>{t['fee']:,}</b></td><td>{t['net']:,}</td></tr>" for t in ts])
    return render_super(f"<div class='box'><h2>Revenue & Fees: UGX {sum(t['fee'] for t in ts):,}</h2><form><input type='date' name='date' value='{date}'><button class='btn'>Filter</button></form><table><tr><th>Date</th><th>WiFi</th><th>Amount</th><th>Fee</th><th>Reseller Gets</th></tr>{rows}</table></div>")

@app.route('/super/reports')
def super_reports():
    u,r=guard_super()
    if r: return r
    data=db().execute("SELECT type,COUNT(*) c,SUM(amount) amt,SUM(fee) fee FROM transactions GROUP BY type").fetchall()
    rows="".join([f"<tr><td>{x['type']}</td><td>{x['c']}</td><td>{x['amt'] or 0:,}</td><td>{x['fee'] or 0:,}</td></tr>" for x in data])
    return render_super(f"<div class='box'><h2>Reports by Payment Type</h2><table><tr><th>Type</th><th>Count</th><th>Sales</th><th>Fees</th></tr>{rows}</table></div>")

@app.route('/super/payouts')
def super_payouts():
    u,r=guard_super()
    if r: return r
    ps=db().execute("SELECT p.*,u.wifi_name FROM payouts p JOIN users u ON p.owner_id=u.id ORDER BY p.id DESC").fetchall()
    rows="".join([f"<tr><td>{p['created']}</td><td>{p['wifi_name']}</td><td>{p['payee']} {p['phone']}</td><td>UGX {p['amount']:,}</td><td>{p['method']}</td><td>{p['status']}</td><td><a href='/super/payout/{p['id']}/PAID'>Approve</a> | <a href='/super/payout/{p['id']}/REJECTED'>Reject</a></td></tr>" for p in ps])
    return render_super(f"<div class='box'><h2>Payout Requests</h2><table><tr><th>Date</th><th>WiFi</th><th>Payee</th><th>Amount</th><th>Method</th><th>Status</th><th>Action</th></tr>{rows}</table></div>")

@app.route('/super/payout/<int:id>/<status>')
def super_payout_action(id,status):
    u,r=guard_super()
    if r: return r
    if status not in ('PAID','REJECTED'): abort(404)
    db().execute("UPDATE payouts SET status=? WHERE id=?",(status,id)); db().commit(); return redirect('/super/payouts')

@app.route('/super/settings',methods=['GET','POST'])
def super_settings():
    u,r=guard_super()
    if r: return r
    if request.method=='POST':
        db().execute("UPDATE settings SET momo_pct=?,paper_pct=?,agent_pct=?,sms_fee=? WHERE id=1",(request.form['momo_pct'],request.form['paper_pct'],request.form['agent_pct'],request.form['sms_fee'])); db().commit()
    s=settings()
    return render_super(f"<div class='box'><h2>System Settings - RONCOM Rates</h2><form method='post'><label>MoMo %</label><input name='momo_pct' type='number' value='{s['momo_pct']}'><label>Paper %</label><input name='paper_pct' type='number' value='{s['paper_pct']}'><label>Agent %</label><input name='agent_pct' type='number' value='{s['agent_pct']}'><label>SMS Fee</label><input name='sms_fee' type='number' value='{s['sms_fee']}'><button class='btn'>Save Rates</button></form></div>")

@app.route('/super/<page>',methods=['GET','POST'])
def super_kv(page):
    u,r=guard_super()
    if r: return r
    fields={'sms':['Provider','API Key','Sender ID'],'gateways':['MTN MoMo Number','MTN API Key','Airtel Number','Airtel API Key','Flutterwave Key']}.get(page)
    if not fields: abort(404)
    if request.method=='POST':
        for i in range(len(fields)): setkv(f"super:{page}:{i}",request.form.get(f'f{i}',''))
    inputs="".join([f"<label>{f}</label><input name='f{i}' value='{kv('super:'+page+':'+str(i))}'>" for i,f in enumerate(fields)])
    return render_super(f"<div class='box'><h2>{page.title()}</h2><form method='post'>{inputs}<button class='btn'>Save</button></form></div>")

# ---------------- HOTSPOT / PORTAL ----------------
@app.route('/hotspot')
@app.route('/portal')
@app.route('/connect')
def hotspot():
    wifi=request.args.get('wifi','RONCOM'); d=db()
    owner=d.execute("SELECT * FROM users WHERE wifi_name=?",(wifi,)).fetchone() or d.execute("SELECT * FROM users WHERE email=?",(SUPER_EMAIL,)).fetchone()
    seed_packages(owner['id'])
    pkgs=d.execute("SELECT * FROM packages WHERE owner_id=?",(owner['id'],)).fetchall(); session['portal_owner']=owner['id']
    pkg_cards="".join([f"<div style='display:flex;justify-content:space-between;background:#fff;padding:12px;border-radius:10px;margin:6px 0'><b>{p['name']}</b><b style='color:#FF0000'>UGX {p['price']:,}</b></div>" for p in pkgs])
    pkg_opts="".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']:,}</option>" for p in pkgs])
    return f"""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;margin:0;background:#0f172a;color:#fff;text-align:center}}.top{{background:#FF0000;padding:20px;box-shadow:0 0 25px rgba(255,0,0,.6)}}.wrap{{max-width:420px;margin:auto;background:#1e293b;color:#fff;border-radius:18px;padding:20px;border:1px solid #334155;border-top:4px solid #FF0000}}input,select{{width:100%;padding:13px;margin:7px 0;border:1px solid #334155;border-radius:10px;box-sizing:border-box;background:#0f172a;color:#fff}}.btn{{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:10px;font-weight:900;box-shadow:0 0 15px rgba(255,0,0,.5)}}</style></head><body><div class='top'><h1>RONCOM</h1><p>{owner['wifi_name']} WiFi</p></div><div class='wrap'><h2>Voucher Login</h2>{pkg_cards}<form method='post' action='/hotspot/connect'><input name='code' placeholder='Voucher Code' required><button class='btn'>CONNECT</button></form><hr><form method='post' action='/portal/pay'><select name='pkg_id'>{pkg_opts}</select><input name='phone' placeholder='MoMo Number' required><button class='btn' style='background:#111'>PAY WITH MoMo</button></form><p style='font-size:12px;color:#94a3b8'>Help: {owner['phone']} | {owner['location']}</p></div></body></html>"""

@app.route('/hotspot/connect', methods=['POST'])
def hotspot_connect():
    code = request.form['code'].strip().upper()
    d = db()
    v = d.execute("SELECT * FROM vouchers WHERE code=?", (code,)).fetchone()
    if not v:
        return f"<div style='font-family:Arial;text-align:center;padding:40px;background:#0f172a;color:#fff;min-height:100vh'><h1 style='color:red'>Invalid Voucher</h1><p>{code} not found</p><a href='/hotspot' style='background:#FF0000;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none'>Try Again</a></div>"
    if v['status'] == 'used':
        return f"<div style='font-family:Arial;text-align:center;padding:40px;background:#0f172a;color:#fff;min-height:100vh'><h1 style='color:red'>Voucher Already Used</h1><p>{code} used at {v['used_at']}</p><a href='/hotspot' style='background:#FF0000;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none'>Buy New</a></div>"
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)", (v['owner_id'], code, request.remote_addr, now()))
    d.execute("UPDATE vouchers SET status='used',used_at=? WHERE code=?", (now(), code))
    d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px;background:#0f172a;color:#fff;min-height:100vh'><div style='background:#1e293b;color:#fff;max-width:400px;margin:auto;padding:30px;border-radius:18px;border-top:4px solid #FF0000'><h1 style='color:#22c55e'>Connected!</h1><p>Voucher: <b style='color:#FF0000'>{code}</b><br>Package: {v['package']}<br>Price: UGX {v['price']:,}</p><p style='background:#22c55e;padding:12px;border-radius:10px'>You are now ONLINE. Enjoy RONCOM WiFi!</p><a href='https://google.com' style='background:#FF0000;color:#fff;padding:13px 25px;border-radius:10px;text-decoration:none;font-weight:bold'>Start Browsing</a></div></div>"

@app.route('/portal/pay', methods=['POST'])
def portal_pay():
    d = db()
    oid = session.get('portal_owner')
    pkg = d.execute("SELECT * FROM packages WHERE id=?", (request.form.get('pkg_id'),)).fetchone()
    if not pkg:
        return redirect('/hotspot')
    s = settings()
    fee = int(pkg['price'] * s['momo_pct'] / 100)
    code = ''.join(random.choices('ABCDEFGHJKLMNPQRSTUVWXYZ23456789', k=6))
    d.execute("INSERT INTO vouchers(owner_id,code,package,price,type,fee,owner_gets,created) VALUES(?,?,?,?,?,?,?,?)",
              (oid, code, pkg['name'], pkg['price'], 'Mobile Money', fee, pkg['price']-fee, now()))
    d.execute("INSERT INTO transactions(owner_id,amount,fee,net,type,description,created) VALUES(?,?,?,?,?,?,?)",
              (oid, pkg['price'], fee, pkg['price']-fee, 'Mobile Money', f"MoMo {code} {request.form.get('phone')}", now()))
    d.commit()
    return f"<div style='font-family:Arial;text-align:center;padding:40px;background:#0f172a;color:#fff;min-height:100vh'><h2>MoMo Demo UGX {pkg['price']:,}</h2><h1 style='color:#FF0000'>{code}</h1><form method='post' action='/hotspot/connect'><input name='code' value='{code}' style='padding:12px;border-radius:8px'><button style='background:#FF0000;color:#fff;padding:12px 20px;border:none;border-radius:8px'>CONNECT</button></form></div>"

@app.route('/hotspot/packages')
def hotspot_packages():
    wifi = request.args.get('wifi', 'RONCOM')
    d = db()
    owner = d.execute("SELECT * FROM users WHERE wifi_name=?", (wifi,)).fetchone() or d.execute("SELECT * FROM users WHERE email=?", (SUPER_EMAIL,)).fetchone()
    pkgs = d.execute("SELECT * FROM packages WHERE owner_id=?", (owner['id'],)).fetchall()
    cards_html = "".join([f"<div style='background:#1e293b;color:#fff;border-radius:16px;overflow:hidden;border:1px solid #334155'><div style='background:#FF0000;color:#fff;padding:15px;text-align:center'><h3 style='margin:0'>{p['name']}</h3><small>{p['duration']}</small></div><div style='padding:18px;text-align:center'><div style='font-size:28px;font-weight:900'>UGX {p['price']:,}</div><form method='post' action='/portal/pay'><input type='hidden' name='pkg_id' value='{p['id']}'><input name='phone' placeholder='MoMo 077...' required style='width:100%;padding:11px;margin:6px 0;background:#0f172a;color:#fff;border:1px solid #334155;border-radius:9px'><button style='width:100%;background:#FF0000;color:#fff;border:none;padding:13px;border-radius:9px;font-weight:900'>BUY WITH MoMo</button></form></div></div>" for p in pkgs])
    return f"<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{{font-family:Arial;margin:0;background:#0f172a;color:#fff}} .top{{background:#FF0000;color:#fff;padding:20px;text-align:center}} .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:15px;max-width:1000px;margin:20px auto;padding:0 15px}}</style></head><body><div class='top'><h1>RONCOM</h1><p>{owner['wifi_name']} - Packages</p><a href='/hotspot?wifi={owner['wifi_name']}' style='color:#fff'>Back to Login</a></div><div class='grid'>{cards_html}</div></body></html>"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
