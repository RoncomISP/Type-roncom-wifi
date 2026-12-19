# ========== roncom SUPER ADMIN ==========
# ADMIN: Roncom256@gmail.com
# BG: #09090b | CARD: #1e293b | PURPLE: #a855f7 | GREEN: #22c55e | YELLOW: #facc15 | GREY: #94a3b8
ADMIN_EMAIL = "Roncom256@gmail.com"

@app.route('/super')
def super_admin():
    o = current_owner()
    if not o: return redirect('/login')
    if o['email'].lower() != ADMIN_EMAIL.lower():
        return "<html><body style='background:#09090b;color:white;font-family:sans-serif;padding:40px;text-align:center'><h2 style='color:#a855f7'>ACCESS DENIED</h2><p style='color:#94a3b8'>Zenfi Super Admin Only</p><a href='/dashboard' style='background:#a855f7;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>Back to My Dashboard</a></body></html>"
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
        badge = "#a855f7" if is_admin == "SUPER ADMIN" else "#38bdf8"
        sellers_rows += f"<div style='display:flex;gap:10px;flex-wrap:wrap;padding:12px;border-bottom:1px solid #334155;align-items:center'><b style='min-width:120px'>{x['name']}</b><span style='color:#94a3b8;min-width:220px'>{x['email']}</span><span style='background:{badge};padding:3px 8px;border-radius:10px;font-size:12px'>{is_admin}</span><span>{s_cnt} vouchers</span><span>Sales: UGX {s_tot}</span><span style='color:#22c55e'>Balance: UGX {s_bal}</span></div>"
    if not sellers_rows: sellers_rows = "<p style='color:#94a3b8'>No sellers yet.</p>"
    vs = d.execute("SELECT v.*, o.name as seller_name FROM vouchers v LEFT JOIN owners o ON v.owner_id=o.id ORDER BY v.id DESC LIMIT 10").fetchall()
    v_rows = ""
    for v in vs:
        seller = v['seller_name'] or "Unknown"
        v_rows += f"<div style='display:flex;gap:10px;padding:10px;border-bottom:1px solid #334155'><b>{v['code']}</b><span>{v['plan']}</span><span>UGX {v['price']}</span><span style='color:#94a3b8'>{seller}</span><span>{v['status']}</span></div>"
    if not v_rows: v_rows = "<p style='color:#94a3b8'>No vouchers yet.</p>"
    return f"""<html><body style='background:#09090b;color:white;font-family:sans-serif;padding:20px'><div style='max-width:900px;margin:auto'><div style='display:flex;justify-content:space-between;flex-wrap:wrap'><h2 style='color:#a855f7;margin:0'>ZENFI - SUPER ADMIN</h2><p style='color:#94a3b8'>{o['email']}</p></div><p style='color:#94a3b8'>You control everything</p><div style='display:flex;gap:10px;flex-wrap:wrap'><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #a855f7'><h4 style='color:#94a3b8;margin:0'>Total Sellers</h4><h2>{total_sellers}</h2></div><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #38bdf8'><h4 style='color:#94a3b8;margin:0'>Vouchers Sold</h4><h2>{total_vouchers}</h2></div><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #22c55e'><h4 style='color:#94a3b8;margin:0'>Total Sales</h4><h2>UGX {total_sales}</h2></div><div style='flex:1;min-width:150px;background:#1e293b;padding:15px;border-radius:10px;border-top:4px solid #facc15'><h4 style='color:#94a3b8;margin:0'>To Pay Out (80%)</h4><h2 style='color:#22c55e'>UGX {total_to_pay}</h2></div></div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>All Sellers</h3>{sellers_rows}</div><br><div style='background:#1e293b;padding:15px;border-radius:10px'><h3>Recent Vouchers - All Sellers</h3>{v_rows}</div><br><a href='/dashboard' style='background:#a855f7;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>My Dashboard</a> <a href='/logout' style='background:#334155;color:white;padding:12px 20px;border-radius:5px;text-decoration:none'>Logout</a></div></body></html>"""
