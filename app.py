import sqlite3, os, secrets
from flask import Flask, request, redirect, session, g

app = Flask(__name__)
app.secret_key = "roncom-secret-2026"
ADMIN_EMAIL = "Roncom256@gmail.com"
DB = "roncom.db"

# ---------- DB ----------
def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    d = g.pop('db', None)
    if d: d.close()

def init_db():
    d = sqlite3.connect(DB)
    d.execute("CREATE TABLE IF NOT EXISTS owners (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, password TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS vouchers (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, code TEXT, plan TEXT, price INTEGER, status TEXT DEFAULT 'active')")
    d.execute("CREATE TABLE IF NOT EXISTS disbursements (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, amount INTEGER)")
    d.execute("CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, name TEXT, phone TEXT)")
    d.commit(); d.close()
init_db()

def current_owner():
    if 'owner_id' not in session: return None
    d = db()
    return d.execute("SELECT * FROM owners WHERE id=?", (session['owner_id'],)).fetchone()

def base(title, color, body):
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:800px;margin:auto'><h2 style='color:{color}'>{title}</h2>{body}</div></body></html>"

# ---------- HOME ----------
@app.route('/')
def home():
    return base("RONCOM", "#ef4444", "<p style='color:#94a3b8'>Sell WiFi. Earn 80%.</p><br><a href='/register' style='background:#ef4444;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>Register as Seller</a> <a href='/login' style='background:#334155;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>Login</a>")

# ---------- REGISTER = RESELLER ONLY ----------
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        d = db()
        if d.execute("SELECT id FROM owners WHERE email=?", (email,)).fetchone():
            return base("Already Exists", "#ef4444", "<p>Email exists. <a href='/login' style='color:#38bdf8'>Login</a></p>")
        d.execute("INSERT INTO owners (name,email,password) VALUES (?,?,?)", (name, email, password))
        d.commit()
        owner = d.execute("SELECT * FROM owners WHERE email=?", (email,)).fetchone()
        session['owner_id'] = owner['id']
        return redirect('/dashboard')
    return "<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:400px;margin:auto;background:#1e293b;padding:20px;border-radius:10px'><h2 style='color:#38bdf8'>CREATE RESELLER ACCOUNT</h2><p style='color:#94a3b8'>Sell WiFi vouchers and earn 80%</p><form method='POST'><input name='name' placeholder='Full Name' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='email' type='email' placeholder='Email' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='password' type='password' placeholder='Password' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><button style='width:100%;background:#0284c7;color:white;padding:12px;border:none;border-radius:5px;font-size:16px'>Create Reseller Account</button></form><p>Already have account? <a href='/login' style='color:#38bdf8'>Login</a></p></div></body></html>"

# ---------- LOGIN ----------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        d = db()
        o = d.execute("SELECT * FROM owners WHERE email=? AND password=?", (email, password)).fetchone()
        if not o:
            return base("Login Failed", "#ef4444", "<p>Wrong email or password. <a href='/login' style='color:#38bdf8'>Try again</a></p>")
        session['owner_id'] = o['id']
        return redirect('/dashboard')
    return "<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:400px;margin:auto;background:#1e293b;padding:20px;border-radius:10px'><h2 style='color:#38bdf8'>LOGIN</h2><form method='POST'><input name='email' type='email' placeholder='Email' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='password' type='password' placeholder='Password' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><button style='width:100%;background:#0284c7;color:white;padding:12px;border:none;border-radius:5px;font-size:16px'>Login</button></form><p>No account? <a href='/register' style='color:#38bdf8'>Register</a></p></div></body></html>"

# ---------- RESELLER DASHBOARD (BLUE) ----------
@app.route('/dashboard')
def dashboard():
    o = current_owner()
    if not o: return redirect('/login')
    d = db()
    tot = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0] or 0
    disb = d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0] or 0
    cnt = d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0] or 0
    bal = int(tot)*80//100 - int(disb)
    vs = d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 5", (o['id'],)).fetchall()
    sales = ""
    for v in vs:
        sales += f"<div style='display:flex;gap:10px;padding:10px;border-bottom:1px solid #334155'><b>{v['code']}</b><span>{v['plan']}</span><span>UGX {v['price']}</span><span>{v['status']}</span></div>"
    if not sales: sales = "<p style='color:#94a3b8'>No sales yet.</p>"
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:700px;margin:auto'><h2 style='color:#38bdf8'>RONCOM - SELLER DASHBOARD</h2><p>{o['name']} - {o['email']}</p><div style='display:flex;gap:10px'><div style='flex:1;background:#1e293b;padding:15px;border-radius:10px'><h3>Total Sales</h3><h2>UGX {tot}</h2><p>{cnt} vouchers</p></div><div style='flex:1;background:#1e293b;padding:15px;border-radius:10px'><h3>Your Balance</h3><h2 style='color:#22c55e'>UGX {bal}</h2><p>You keep 80%</p></div></div><br><div style='background:#1e293b;padding:15px;border-radius:10px;display:flex;gap:10px;flex-wrap:wrap'><a href='/vouchers' style='background:#0284c7;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Vouchers</a><a href='/customers' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Customers</a><a href='/payout' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Payout</a><a href='/logout' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Logout</a></div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>Recent Sales</h3>{sales}</div></div></body></html>"

# ---------- VOUCHERS ----------
@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o = current_owner()
    if not o: return redirect('/login')
    d = db()
    if request.method == 'POST':
        plan = request.form.get('plan','1 Hour')
        price = int(request.form.get('price','1000') or 1000)
        code = "RC" + secrets.token_hex(3).upper()
        d.execute("INSERT INTO vouchers (owner_id, code, plan, price) VALUES (?,?,?,?)", (o['id'], code, plan, price))
        d.commit()
        return redirect('/vouchers')
    vs = d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows = ""
    for v in vs:
        rows += f"<div style='display:flex;gap:10px;padding:10px;border-bottom:1px solid #334155'><b>{v['code']}</b><span>{v['plan']}</span><span>UGX {v['price']}</span><span>{v['status']}</span></div>"
    if not rows: rows = "<p style='color:#94a3b8'>No vouchers yet. Create one below.</p>"
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:700px;margin:auto'><h2 style='color:#38bdf8'>MY VOUCHERS</h2><div style='background:#1e293b;padding:15px;border-radius:10px'>{rows}</div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>Create Voucher</h3><form method='POST'><input name='plan' placeholder='Plan e.g. 1 Hour' value='1 Hour' style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='price' type='number' placeholder='Price UGX' value='1000' style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><button style='width:100%;background:#0284c7;color:white;padding:12px;border:none;border-radius:5px'>Create Voucher</button></form></div><br><a href='/dashboard' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Back to Dashboard</a></div></body></html>"

# ---------- CUSTOMERS ----------
@app.route('/customers', methods=['GET','POST'])
def customers():
    o = current_owner()
    if not o: return redirect('/login')
    d = db()
    if request.method == 'POST':
        d.execute("INSERT INTO customers (owner_id, name, phone) VALUES (?,?,?)", (o['id'], request.form.get('name',''), request.form.get('phone','')))
        d.commit()
        return redirect('/customers')
    cs = d.execute("SELECT * FROM customers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows = "".join([f"<div style='padding:10px;border-bottom:1px solid #334155'><b>{c['name']}</b> - {c['phone']}</div>" for c in cs]) or "<p style='color:#94a3b8'>No customers yet.</p>"
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:700px;margin:auto'><h2 style='color:#38bdf8'>MY CUSTOMERS</h2><div style='background:#1e293b;padding:15px;border-radius:10px'>{rows}</div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><form method='POST'><input name='name' placeholder='Customer Name' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='phone' placeholder='Phone' style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><button style='width:100%;background:#0284c7;color:white;padding:12px;border:none;border-radius:5px'>Add Customer</button></form></div><br><a href='/dashboard' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Back</a></div></body></html>"

# ---------- PAYOUT ----------
@app.route('/payout')
def payout():
    o = current_owner()
    if not o: return redirect('/login')
    d = db()
    tot = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0] or 0
    disb = d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0] or 0
    bal = int(tot)*80//100 - int(disb)
    return base("PAYOUT", "#22c55e", f"<div style='background:#1e293b;padding:20px;border-radius:10px'><h3>Your Balance: UGX {bal}</h3><p style='color:#94a3b8'>Request payout via WhatsApp to Super Admin (Roncom256@gmail.com)</p></div><br><a href='/dashboard' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Back</a>")

# ---------- SUPER ADMIN (RED) - COMPLETE ----------
@app.route('/super')
def super_admin():
    o = current_owner()
    if not o: return redirect('/login')
    if o['email'].lower() != ADMIN_EMAIL.lower():
        return "<html><body style='background:#09090b;color:white;font-family:sans-serif;padding:40px;text-align:center'><h2 style='color:#ef4444'>ACCESS DENIED</h2><p style='color:#94a3b8'>Super Admin Only</p><a href='/dashboard' style='background:#ef4444;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>Back to My Dashboard</a></body></html>"
    d = db()
    total_sellers = d.execute("SELECT COUNT(*) FROM owners").fetchone()[0] or 0
    total_vouchers = d.execute("SELECT COUNT(*) FROM vouchers").fetchone()[0] or 0
    total_sales = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers").fetchone()[0] or 0
    total_disb = d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements").fetchone()[0] or 0
    total_to_pay = int(total_sales)*80//100 - int(total_disb)
    owners = d.execute("SELECT * FROM owners ORDER BY id DESC").fetchall()
    sellers_rows = ""
    for x in owners:
        s_tot = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (x['id'],)).fetchone()[0] or 0
        s_cnt = d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (x['id'],)).fetchone()[0] or 0
        s_bal = int(s_tot)*80//100
        is_admin = "SUPER ADMIN" if x['email'].lower() == ADMIN_EMAIL.lower() else "SELLER"
        badge = "#ef4444" if is_admin == "SUPER ADMIN" else "#38bdf8"
        sellers_rows += f"<div style='display:flex;gap:10px;flex-wrap:wrap;padding:12px;border-bottom:1px solid #334155;align-items:center'><b style='min-width:120px'>{x['name']}</b><span style='color:#94a3b8;min-width:220px'>{x['email']}</span><span style='background:{badge};padding:3px 8px;border-radius:10px;font-size:12px'>{is_admin}</span><span>{s_cnt} vouchers</span><span>Sales: UGX {s_tot}</span><span style='color:#22c55e'>Balance: UGX {s_bal}</span></div>"
    if not sellers_rows: sellers_rows = "<p style='color:#94a3b8'>No sellers yet.</p>"
    vs = d.execute("SELECT v.*, o.name as seller_name FROM vouchers v LEFT JOIN owners o ON v.owner_id=o.id ORDER BY v.id DESC LIMIT 10").fetchall()
    v_rows = ""
    for v in vs:
        seller = v['seller_name'] or "Unknown"
        v_rows += f"<div style='display:flex;gap:10px;padding:10px;border-bottom:1px solid #334155'><b>{v['code']}</b><span>{v['plan']}</span><span>UGX {v['price']}</span><span style='color:#94a3b8'>{seller}</span><span>{v['status']}</span></div>"
    if not v_rows: v_rows = "<p style='color:#94a3b8'>No vouchers yet.</p>"
    return f"""<html><body style='background:#09090b;color:white;font-family:sans-serif;padding:20px'><div style='max-width:900px;margin:auto'><div style='display:flex;justify-content:space-between;flex-wrap:wrap'><h2 style='color:#ef4444;margin:0'>RONCOM - SUPER ADMIN</h2><p style='color:#94a3b8'>{o['email']}</p></div><p style='color:#94a3b8'>You control everything</p><div style='display:flex;gap:10px;flex-wrap:wrap'><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #ef4444'><h4 style='color:#94a3b8;margin:0'>Total Sellers</h4><h2>{total_sellers}</h2></div><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #38bdf8'><h4 style='color:#94a3b8;margin:0'>Vouchers Sold</h4><h2>{total_vouchers}</h2></div><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #22c55e'><h4 style='color:#94a3b8;margin:0'>Total Sales</h4><h2>UGX {total_sales}</h2></div><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #facc15'><h4 style='color:#94a3b8;margin:0'>To Pay Out (80%)</h4><h2 style='color:#22c55e'>UGX {total_to_pay}</h2></div></div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>All Sellers</h3>{sellers_rows}</div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>Recent Vouchers - All Sellers</h3>{v_rows}</div><br><a href='/dashboard' style='background:#ef4444;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>My Dashboard</a> <a href='/logout' style='background:#334155;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>Logout</a></div></body></html>"""

# ---------- LOGOUT ----------
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
