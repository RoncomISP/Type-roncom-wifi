import sqlite3, os, secrets
from flask import Flask, request, redirect, session, g

app = Flask(__name__)
app.secret_key = "roncom-secret-123"
DB = "roncom.db"

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close(e):
    d = g.pop('db', None)
    if d: d.close()

def init():
    d = db()
    d.execute("CREATE TABLE IF NOT EXISTS owners(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, password TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS vouchers(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, code TEXT, plan TEXT, price INTEGER, status TEXT DEFAULT 'unused')")
    d.execute("CREATE TABLE IF NOT EXISTS disbursements(id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER, amount INTEGER)")
    d.commit()

with app.app_context():
    init()

def current_owner():
    oid = session.get('owner_id')
    if not oid: return None
    return db().execute("SELECT * FROM owners WHERE id=?", (oid,)).fetchone()

@app.route('/')
def home():
    return redirect('/login')

@app.route('/register', methods=['GET','POST'])
def register():
    # REGISTER = CREATE RESELLER ACCOUNT ONLY
    # New person -> Reseller Dashboard (/dashboard)
    # Never goes to Super Admin (/super)
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip().lower()
        password = request.form.get('password','')
        d = db()
        exists = d.execute("SELECT id FROM owners WHERE email=?", (email,)).fetchone()
        if exists:
            return "<h2 style='font-family:sans-serif;padding:40px'>Email already exists. <a href='/login'>Login instead</a></h2>"
        d.execute("INSERT INTO owners (name,email,password) VALUES (?,?,?)", (name, email, password))
        d.commit()
        owner = d.execute("SELECT * FROM owners WHERE email=?", (email,)).fetchone()
        session['owner_id'] = owner['id']
        # NEW SELLER -> GO TO RESELLER DASHBOARD
        return redirect('/dashboard')
    return "<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:400px;margin:auto;background:#1e293b;padding:20px;border-radius:10px'><h2 style='color:#38bdf8'>CREATE RESELLER ACCOUNT</h2><p style='color:#94a3b8'>Sell WiFi vouchers and earn 80%</p><form method='POST'><input name='name' placeholder='Full Name' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='email' type='email' placeholder='Email' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><input name='password' type='password' placeholder='Password' required style='width:100%;padding:12px;margin:8px 0;border-radius:5px;border:none'><button style='width:100%;background:#0284c7;color:white;padding:12px;border:none;border-radius:5px;font-size:16px'>Create Reseller Account</button></form><p>Already have account? <a href='/login' style='color:#38bdf8'>Login</a></p></div></body></html>"

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        em = request.form.get('email', '')
        pw = request.form.get('password', '')
        o = db().execute("SELECT * FROM owners WHERE email=? AND password=?", (em, pw)).fetchone()
        if o:
            session['owner_id'] = o['id']
            return redirect('/dashboard')
        return "Wrong email or password. <a href='/login'>Try again</a>"
    return "<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:40px'><div style='max-width:480px;margin:auto;background:#1e293b;padding:20px;border-radius:10px'><h2>Login - Roncom</h2><form method='POST'><input name='email' placeholder='Email' required style='width:100%;padding:10px;margin:5px 0'><br><input name='password' type='password' placeholder='Password' required style='width:100%;padding:10px;margin:5px 0'><br><button style='width:100%;padding:10px;background:#ef4444;color:white;border:none;border-radius:5px'>Login</button></form><p><a href=\"/register\" style=\"color:#ef4444\">Create Account</a></p></div></body></html>"

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

ADMIN_EMAIL = "Roncom256@gmail.com"

@app.route('/dashboard')
def dashboard():
    o = current_owner()
    if not o: return redirect('/login')
    d = db()
    tot = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    disb = d.execute("SELECT COALESCE(SUM(amount),0) FROM disbursements WHERE owner_id=?", (o['id'],)).fetchone()[0]
    cnt = d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (o['id'],)).fetchone()[0]
    bal = int(tot or 0)*80//100 - int(disb or 0)
    vs = d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC LIMIT 5", (o['id'],)).fetchall()
    sales = ""
    for v in vs:
        sales += f"<div style='display:flex;gap:10px;padding:10px;border-bottom:1px solid #334155'><b>{v['code']}</b><span>{v['plan']}</span><span>UGX {v['price']}</span><span>{v['status']}</span></div>"
    if not sales: sales = "<p style='color:#94a3b8'>No sales yet.</p>"
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:700px;margin:auto'><h2 style='color:#38bdf8'>RONCOM - SELLER DASHBOARD</h2><p>{o['name']} - {o['email']}</p><div style='display:flex;gap:10px'><div style='flex:1;background:#1e293b;padding:15px;border-radius:10px'><h3>Total Sales</h3><h2>UGX {tot or 0}</h2><p>{cnt} vouchers</p></div><div style='flex:1;background:#1e293b;padding:15px;border-radius:10px'><h3>Your Balance</h3><h2>UGX {bal}</h2><p>You keep 80%</p></div></div><br><div style='background:#1e293b;padding:15px;border-radius:10px;display:flex;gap:10px;flex-wrap:wrap'><a href='/vouchers' style='background:#0284c7;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Vouchers</a><a href='/customers' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Customers</a><a href='/payout' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Payout</a><a href='/logout' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Logout</a></div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>Recent Sales</h3>{sales}</div></div></body></html>"

@app.route('/super')
def super_admin():
    o = current_owner()
    if not o: return redirect('/login')
    if o['email'].lower() != ADMIN_EMAIL.lower():
        return "<h2 style='font-family:sans-serif;padding:40px'>Access Denied - Super Admin Only<br><a href='/dashboard'>Back to My Dashboard</a></h2>"
    d = db()
    owners = d.execute("SELECT * FROM owners ORDER BY id").fetchall()
    rows = ""
    for x in owners:
        tot = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (x['id'],)).fetchone()[0] or 0
        cnt = d.execute("SELECT COUNT(*) FROM vouchers WHERE owner_id=?", (x['id'],)).fetchone()[0] or 0
        tag = " - SUPER ADMIN" if x['email'].lower() == ADMIN_EMAIL.lower() else " - SELLER"
        rows += f"<div style='display:flex;gap:10px;padding:12px;border-bottom:1px solid #334155'><b>{x['name']}</b><span>{x['email']}{tag}</span><span>{cnt} vouchers</span><span>UGX {tot}</span></div>"
    return f"<html><body style='background:#09090b;color:white;font-family:sans-serif;padding:20px'><div style='max-width:800px;margin:auto'><h2 style='color:#ef4444'>RONCOM - SUPER ADMIN</h2><p>Logged in as {o['email']} - You control everything</p><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>All Sellers</h3>{rows}</div><br><a href='/dashboard' style='background:#ef4444;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Back to My Dashboard</a> <a href='/logout' style='background:#334155;color:white;padding:10px 15px;border-radius:5px;text-decoration:none'>Logout</a></div></body></html>"
@app.route('/vouchers', methods=['GET','POST'])
def vouchers():
    o = current_owner()
    if not o: return redirect('/login')
    d = db()
    if request.method == 'POST':
        plan = request.form.get('plan', '1 Hour')
        price = int(request.form.get('price', '1000'))
        code = secrets.token_hex(3).upper()
        d.execute("INSERT INTO vouchers(owner_id,code,plan,price) VALUES(?,?,?,?)", (o['id'], code, plan, price))
        d.commit()
        return redirect('/vouchers')
    vs = d.execute("SELECT * FROM vouchers WHERE owner_id=? ORDER BY id DESC", (o['id'],)).fetchall()
    rows = ""
    for v in vs:
        rows += f"<div style='padding:10px;border-bottom:1px solid #334155'><b>{v['code']}</b> - {v['plan']} - UGX {v['price']} - {v['status']}</div>"
    if not rows: rows = "<p>No vouchers yet.</p>"
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:600px;margin:auto'><h2>Vouchers</h2><form method='POST' style='background:#1e293b;padding:15px;border-radius:10px'><input name='plan' placeholder='Plan e.g. 1 Hour' required style='padding:10px;width:45%'><input name='price' placeholder='Price' type='number' required style='padding:10px;width:45%'><br><br><button style='padding:10px;background:#ef4444;color:white;border:none;border-radius:5px'>Generate Voucher</button></form><br><div style='background:#1e293b;padding:15px;border-radius:10px'>{rows}</div><br><a href='/dashboard' style='color:#ef4444'>Back to Dashboard</a></div></body></html>"

@app.route('/super')
def super_admin():
    o = current_owner()
    if not o: return redirect('/login')
    if o['id'] != 1: return "Only Super Admin (No.1) can view this page. <a href='/dashboard'>Back</a>"
    d = db()
    owners = d.execute("SELECT * FROM owners ORDER BY id").fetchall()
    rows = ""
    for x in owners:
        tot = d.execute("SELECT COALESCE(SUM(price),0) FROM vouchers WHERE owner_id=?", (x['id'],)).fetchone()[0]
        rows += f"<div style='padding:10px;border-bottom:1px solid #334155'>#{x['id']} <b>{x['name']}</b> - {x['email']} - Sales UGX {tot}</div>"
    return f"<html><body style='background:#0f172a;color:white;font-family:sans-serif;padding:20px'><div style='max-width:700px;margin:auto'><h2 style='color:#ef4444'>SUPER ADMIN</h2><div style='background:#1e293b;padding:15px;border-radius:10px'>{rows}</div><br><a href='/dashboard' style='color:#ef4444'>Back to Dashboard</a></div></body></html>"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
