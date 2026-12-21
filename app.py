# ============================================================
# RONCOM CAPTIVE PORTAL - Like ZenFi Hotspot Login
# Customer connects to WiFi -> Sees this page -> Enter Voucher -> Internet ON
# ============================================================
@app.route('/hotspot')
@app.route('/captive-login')
@app.route('/login-hotspot')
def hotspot_login():
    wifi = request.args.get('wifi', 'RONCOM')
    d = db()
    owner = d.execute("SELECT * FROM users WHERE wifi_name=?", (wifi,)).fetchone() \
        or d.execute("SELECT * FROM users WHERE email=?", (SUPER_EMAIL,)).fetchone()
    pkgs = d.execute("SELECT * FROM packages WHERE owner_id=?", (owner['id'],)).fetchall()
    session['portal_owner'] = owner['id']
    pkg_cards = "".join([f"<div style='display:flex;justify-content:space-between;background:#fff;padding:12px;border-radius:10px;margin:6px 0;border:1px solid #FFE5E5'><b>{p['name']} <small style='color:#888'>{p['duration']}</small></b><b style='color:#FF0000'>UGX {p['price']:,}</b></div>" for p in pkgs])
    pkg_opts = "".join([f"<option value='{p['id']}'>{p['name']} - UGX {p['price']:,}</option>" for p in pkgs])
    return f"""<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>{owner['wifi_name']} - RONCOM WiFi Login</title><style>
*{{box-sizing:border-box}}body{{font-family:Arial;margin:0;background:#1A0000;color:#fff;text-align:center}}
.top{{background:#FF0000;padding:20px}} .top h1{{margin:0;font-size:32px}} .top p{{margin:5px;opacity:.9}}
.wrap{{max-width:420px;margin:-10px auto 20px;background:#fff;color:#111;border-radius:18px;padding:20px;box-shadow:0 10px 30px rgba(0,0,0,.4)}}
.tabs{{display:flex;gap:8px;margin-bottom:15px}} .tab{{flex:1;padding:12px;border-radius:10px;border:2px solid #FF0000;font-weight:800;cursor:pointer;background:#fff;color:#FF0000}} .tab.active{{background:#FF0000;color:#fff}}
input,select{{width:100%;padding:13px;margin:7px 0;border:2px solid #E5E7EB;border-radius:10px}} .btn{{width:100%;background:#FF0000;color:#fff;border:none;padding:15px;border-radius:10px;font-weight:900;font-size:16px;cursor:pointer;margin-top:8px}} .btn-dark{{background:#111}}
.pkg{{text-align:left}} .help{{font-size:12px;color:#888;margin-top:12px}} .footer{{font-size:11px;opacity:.7;margin:15px}}
</style></head><body>
<div class='top'><h1>RONCOM</h1><p>{owner['wifi_name']} WiFi</p><p>🔥 Fast • Cheap • Reliable</p></div>
<div class='wrap'>
<div class='tabs'><div class='tab active' onclick="show('voucher')">🎫 VOUCHER</div><div class='tab' onclick="show('buy')">💰 BUY WiFi</div></div>

<div id='voucherDiv'>
<h2 style='margin:0'>Welcome Back!</h2><p style='color:#888;font-size:13px'>Enter your voucher code to connect</p>
<form method='post' action='/hotspot/connect'>
<input name='code' placeholder='Enter Voucher Code e.g. A1B2C3' required style='text-transform:uppercase;text-align:center;font-weight:900;font-size:18px;letter-spacing:2px'>
<button class='btn'>CONNECT NOW →</button>
</form>
<p class='help'>No voucher? Click BUY WiFi above ↑</p>
</div>

<div id='buyDiv' style='display:none'>
<h2 style='margin:0'>Buy WiFi Instantly</h2>
<div class='pkg'>{pkg_cards}</div>
<form method='post' action='/portal/pay'>
<select name='pkg_id'>{pkg_opts}</select>
<input name='phone' placeholder='MoMo Number e.g. 0771234567' required>
<select name='network'><option>MTN MoMo</option><option>Airtel Money</option></select>
<button class='btn'>PAY WITH MoMo →</button>
</form>
</div>

<div style='background:#FFF0F0;padding:12px;border-radius:10px;margin-top:15px;text-align:left;font-size:13px'>
<b>📞 Need Help?</b><br>WhatsApp: {owner['phone']}<br>Location: {owner['location']}<br>Seller: {owner['name']}
</div>
<p class='help'>By connecting you agree to RONCOM Fair Use Policy</p>
</div>
<div class='footer'>© 2026 RONCOM • Powered by RONCOM Billing • <span style='color:#FF8080'>#FF0000 LOCKED</span></div>
<script>
function show(t){{document.getElementById('voucherDiv').style.display=t=='voucher'?'block':'none';document.getElementById('buyDiv').style.display=t=='buy'?'block':'none';document.querySelectorAll('.tab').forEach(e=>e.classList.remove('active'));event.target.classList.add('active');}}
</script></body></html>"""

@app.route('/hotspot/connect',methods=['POST'])
def hotspot_connect():
    code = request.form['code'].strip().upper()
    d = db()
    v = d.execute("SELECT * FROM vouchers WHERE code=?", (code,)).fetchone()
    if not v:
        return f"<div style='font-family:Arial;text-align:center;padding:40px'><h1 style='color:red'>❌ Invalid Voucher</h1><p>Code {code} not found</p><a href='/hotspot' style='background:#FF0000;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold'>Try Again</a></div>"
    if v['status']=='used':
        return f"<div style='font-family:Arial;text-align:center;padding:40px'><h1 style='color:red'>⚠️ Voucher Already Used</h1><p>{code} was used at {v['used_at']}</p><a href='/hotspot' style='background:#FF0000;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:bold'>Buy New One</a></div>"
    d.execute("INSERT INTO sessions(owner_id,voucher_code,user_ip,started) VALUES(?,?,?,?)",(v['owner_id'],code,request.remote_addr,now()))
    d.execute("UPDATE vouchers SET status='used',used_at=? WHERE code=?",(now(),code)); d.commit()
    return f"""<div style='font-family:Arial;text-align:center;padding:40px;background:#1A0000;color:#fff;min-height:100vh'>
    <div style='background:#fff;color:#111;max-width:400px;margin:auto;padding:30px;border-radius:18px'>
    <h1 style='color:green;font-size:50px;margin:0'>✅</h1><h1>Connected!</h1>
    <p>Voucher: <b style='color:#FF0000'>{code}</b><br>Package: {v['package']}<br>Price: UGX {v['price']:,}</p>
    <p style='background:#DCFCE7;padding:12px;border-radius:10px'>You are now ONLINE. Enjoy RONCOM WiFi!</p>
    <a href='https://google.com' style='background:#FF0000;color:#fff;padding:13px 25px;border-radius:10px;text-decoration:none;font-weight:bold;display:inline-block'>Start Browsing →</a>
    </div><p style='margin-top:15px;font-size:12px;opacity:.7'>© 2026 RONCOM</p></div>"""
