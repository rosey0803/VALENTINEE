from flask import Flask, render_template, request, session, redirect, url_for, jsonify, flash
import sqlite3, json, os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'valentinee_secret_2025_x'
DB_PATH = 'valentine_new.db'
NOMOR_WA = "6285702094908"

# ================================================================
# DATABASE
# ================================================================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL, email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL, role TEXT DEFAULT 'user',
        phone TEXT DEFAULT '', address TEXT DEFAULT '',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, price INTEGER NOT NULL,
        desc TEXT DEFAULT '', img TEXT DEFAULT 'default.jpg',
        stock INTEGER DEFAULT 99, category TEXT DEFAULT 'lainnya',
        is_active INTEGER DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL, items_json TEXT NOT NULL DEFAULT '[]',
        total INTEGER NOT NULL DEFAULT 0,
        for_name TEXT DEFAULT '', from_name TEXT DEFAULT '',
        message TEXT DEFAULT '', address TEXT DEFAULT '',
        phone TEXT DEFAULT '', payment_method TEXT DEFAULT 'transfer_bca',
        status TEXT DEFAULT 'pending', notes TEXT DEFAULT '',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS menfess (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
        from_name TEXT DEFAULT 'Anonim', to_name TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS reactions (
        menfess_id INTEGER NOT NULL, ip_address TEXT NOT NULL,
        reaction_type TEXT NOT NULL,
        PRIMARY KEY (menfess_id, ip_address))''')

    c.execute('''CREATE TABLE IF NOT EXISTS wishlists (
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
        name TEXT NOT NULL, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    # NEW: Compatibility results
    c.execute('''CREATE TABLE IF NOT EXISTS compatibility_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name_a TEXT NOT NULL, name_b TEXT NOT NULL,
        mbti_a TEXT DEFAULT '', mbti_b TEXT DEFAULT '',
        zodiac_a TEXT DEFAULT '', zodiac_b TEXT DEFAULT '',
        birth_order_a INTEGER DEFAULT 1, birth_order_b INTEGER DEFAULT 1,
        score REAL DEFAULT 0,
        answer_score REAL DEFAULT 0, mbti_score REAL DEFAULT 0,
        zodiac_score REAL DEFAULT 0, lifestyle_score REAL DEFAULT 0,
        result_text TEXT DEFAULT '',
        answers_json TEXT DEFAULT '{}',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    # NEW: Wrapped data
    c.execute('''CREATE TABLE IF NOT EXISTS wrapped_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name_self TEXT DEFAULT '',
        name_partner TEXT DEFAULT '',
        first_meet TEXT DEFAULT '',
        first_meet_story TEXT DEFAULT '',
        song TEXT DEFAULT '',
        memory TEXT DEFAULT '',
        total_chats INTEGER DEFAULT 0,
        total_calls INTEGER DEFAULT 0,
        total_fights INTEGER DEFAULT 0,
        chaotic_moment TEXT DEFAULT '',
        relationship_type TEXT DEFAULT '',
        final_message TEXT DEFAULT '',
        stats_json TEXT DEFAULT '{}',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP)''')

    # Seed admin
    c.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users (username,email,password_hash,role) VALUES (?,?,?,?)",
                  ('rose','rose@valentinee.com', generate_password_hash('3333333'),'admin'))

    # Seed products
    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        prods = [
            ("Red Velvet Cake",150000,"Kue cokelat lembut dengan cream cheese frosting premium","red_velvet.jpg",20,"cake"),
            ("Mawar Merah",200000,"Bouquet mawar 12 kuntum elegan dan segar","mawar.jpg",15,"bunga"),
            ("Ferrero Rocher",85000,"Cokelat premium isi 12 pcs kemasan mewah","ferrero.jpg",30,"cokelat"),
            ("Strawberry Choco",65000,"Strawberry segar dibalut cokelat leleh berkualitas","strawberry_choco.jpg",25,"cokelat"),
            ("Hampers Special",100000,"Hampers spesial berisi berbagai hadiah romantis","hampers.jpg",10,"hampers"),
            ("Lilin Aromaterapi",65000,"Lilin aroma therapy dengan wangi romantic rose","lilin.jpg",40,"lainnya"),
        ]
        c.executemany("INSERT INTO products (name,price,desc,img,stock,category) VALUES (?,?,?,?,?,?)", prods)

    conn.commit(); conn.close()

init_db()

# ================================================================
# HELPERS
# ================================================================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_current_user():
    uid = session.get('user_id')
    if not uid: return None
    conn = get_db()
    u = conn.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
    conn.close(); return u

def login_required(f):
    @wraps(f)
    def dec(*a, **kw):
        if not session.get('user_id'):
            flash('Silakan login dulu!', 'warning')
            return redirect(url_for('login'))
        return f(*a, **kw)
    return dec

def admin_required(f):
    @wraps(f)
    def dec(*a, **kw):
        u = get_current_user()
        if not u or u['role'] != 'admin':
            flash('Akses khusus admin!', 'error')
            return redirect(url_for('login'))
        return f(*a, **kw)
    return dec

def get_products(active_only=True, category=None):
    conn = get_db()
    conds, params = [], []
    if active_only: conds.append('is_active=1')
    if category: conds.append('category=?'); params.append(category)
    q = 'SELECT * FROM products'
    if conds: q += ' WHERE ' + ' AND '.join(conds)
    q += ' ORDER BY id'
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_ip(): return request.remote_addr

@app.context_processor
def inject_globals():
    cart = session.get('cart', [])
    return dict(cart_count=sum(i['qty'] for i in cart), current_user=get_current_user())

@app.template_filter('format_number')
def format_number(n):
    try: return "{:,}".format(int(n)).replace(",", ".")
    except: return str(n)

@app.template_filter('format_date')
def format_date(s):
    try: return datetime.strptime(str(s), '%Y-%m-%d %H:%M:%S').strftime('%d %b %Y, %H:%M')
    except: return s or '-'

STATUS_INFO = {
    'pending':    {'label':'Menunggu Konfirmasi','icon':'⏳','cls':'s-pending'},
    'confirmed':  {'label':'Dikonfirmasi',       'icon':'✅','cls':'s-confirmed'},
    'processing': {'label':'Sedang Diproses',    'icon':'📦','cls':'s-processing'},
    'shipped':    {'label':'Dalam Pengiriman',   'icon':'🚚','cls':'s-shipped'},
    'delivered':  {'label':'Selesai',            'icon':'🎉','cls':'s-delivered'},
    'cancelled':  {'label':'Dibatalkan',         'icon':'❌','cls':'s-cancelled'},
}
app.jinja_env.globals['STATUS_INFO'] = STATUS_INFO

# ================================================================
# COMPATIBILITY SCORING (Python-side)
# ================================================================
MBTI_TYPES = ['INTJ','INTP','ENTJ','ENTP','INFJ','INFP','ENFJ','ENFP',
              'ISTJ','ISFJ','ESTJ','ESFJ','ISTP','ISFP','ESTP','ESFP']

ZODIAC_ELEMENTS = {
    'fire':  ['Aries','Leo','Sagittarius'],
    'earth': ['Taurus','Virgo','Capricorn'],
    'air':   ['Gemini','Libra','Aquarius'],
    'water': ['Cancer','Scorpio','Pisces'],
}

def get_zodiac_element(zodiac):
    for el, signs in ZODIAC_ELEMENTS.items():
        if zodiac in signs: return el
    return None

def calc_mbti_score(a, b):
    if not a or not b or len(a) != 4 or len(b) != 4: return 50
    score = 0
    for ca, cb in zip(a.upper(), b.upper()):
        if ca == cb: score += 20
        else: score += 15
    return min(score, 80) / 80 * 100

def calc_zodiac_score(a, b):
    if not a or not b: return 65
    if a == b: return 95
    ea, eb = get_zodiac_element(a), get_zodiac_element(b)
    if ea == eb: return 90
    compatible = [{'fire','air'}, {'earth','water'}]
    for pair in compatible:
        if {ea, eb} == pair: return 80
    return 60

def calc_answer_score(answers):
    if not answers: return 50
    total, count = 0, 0
    for key, val in answers.items():
        if '_a' in key:
            q_id = key.replace('_a', '')
            b_key = q_id + '_b'
            if b_key in answers:
                va, vb = int(val), int(answers[b_key])
                diff = abs(va - vb)
                if diff == 0: total += 100
                elif diff == 1: total += 75
                else: total += 50
                count += 1
    return total / count if count > 0 else 50

def calc_lifestyle_score(birth_a, birth_b):
    # Birth order compatibility heuristic
    try:
        a, b = int(birth_a), int(birth_b)
        diff = abs(a - b)
        if diff == 0: return 70   # same birth order: sometimes clash
        elif diff == 1: return 85  # adjacent: complementary
        elif diff == 2: return 80
        else: return 75
    except: return 70

def generate_result_text(score, name_a, name_b, mbti_a, mbti_b, zodiac_a, zodiac_b):
    if score >= 90:
        rel = "Soulmate Sejati 💑"
        strength = "Komunikasi luar biasa, nilai hidup selaras, saling melengkapi sempurna"
        weakness = "Bisa terlalu nyaman sampai lupa berkembang individu"
        comment = f"Serius, {name_a} dan {name_b} ini kayak dijodohkan alam semesta! 🌟"
    elif score >= 80:
        rel = "Pasangan Ideal 💕"
        strength = "Saling memahami, keseimbangan baik antara perbedaan dan kesamaan"
        weakness = "Perlu kerja keras di komunikasi saat konflik"
        comment = f"{name_a} dan {name_b} cocok banget! Tinggal jaga komunikasinya ya~ 😊"
    elif score >= 70:
        rel = "Pasangan Berpotensi ✨"
        strength = "Ada chemistry yang kuat, bisa saling belajar banyak"
        weakness = "Perbedaan karakter perlu dijembatani dengan sabar"
        comment = f"Hubungan {name_a} & {name_b} butuh usaha, tapi worth it! 💪"
    elif score >= 60:
        rel = "Butuh Usaha Extra 🌱"
        strength = "Perbedaan bisa jadi kekuatan kalau dikelola dengan baik"
        weakness = "Banyak perbedaan fundamental yang perlu dikomunikasikan"
        comment = f"Hmm, {name_a} & {name_b} kayak api sama air — bisa hangat, bisa juga... 🔥💧"
    else:
        rel = "Challenge Accepted 🎯"
        strength = "Kalau berhasil, kalian akan jadi couple paling tangguh!"
        weakness = "Banyak sekali yang perlu diselaraskan"
        comment = f"Yakin {name_a} & {name_b}? Ini akan jadi petualangan yang... menantang 😅"

    return json.dumps({'rel': rel, 'strength': strength, 'weakness': weakness, 'comment': comment})

# ================================================================
# AUTH ROUTES
# ================================================================
@app.route('/')
def landing():
    u = get_current_user()
    if u: return redirect(url_for('admin_panel') if u['role']=='admin' else url_for('home'))
    return render_template('landing.html')

@app.route('/register', methods=['GET','POST'])
def register():
    u = get_current_user()
    if u: return redirect(url_for('admin_panel') if u['role']=='admin' else url_for('home'))
    if request.method == 'POST':
        username = request.form.get('username','').strip()
        email    = request.form.get('email','').strip()
        password = request.form.get('password','')
        role     = request.form.get('role','user')
        if len(username) < 3:
            flash('Username minimal 3 karakter!', 'error')
            return render_template('landing.html', tab='register')
        if len(password) < 6:
            flash('Password minimal 6 karakter!', 'error')
            return render_template('landing.html', tab='register')
        admin_code = request.form.get('admin_code','')
        if role == 'admin' and admin_code != 'ROSE2025':
            flash('Kode admin salah!', 'error')
            return render_template('landing.html', tab='register')
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (username,email,password_hash,role) VALUES (?,?,?,?)',
                         (username, email, generate_password_hash(password), role))
            conn.commit()
            user = conn.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
            session['user_id'] = user['id']
            flash(f'Akun berhasil dibuat! Selamat datang, {username} 🎉', 'success')
            return redirect(url_for('admin_panel') if role=='admin' else url_for('home'))
        except sqlite3.IntegrityError:
            flash('Username atau email sudah dipakai!', 'error')
        finally:
            conn.close()
    return render_template('landing.html', tab='register')

@app.route('/login', methods=['GET','POST'])
def login():
    u = get_current_user()
    if u: return redirect(url_for('admin_panel') if u['role']=='admin' else url_for('home'))
    if request.method == 'POST':
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username=?', (request.form.get('username',''),)).fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], request.form.get('password','')):
            session['user_id'] = user['id']
            flash(f'Selamat datang, {user["username"]}! 💕', 'success')
            return redirect(url_for('admin_panel') if user['role']=='admin' else url_for('home'))
        flash('Username atau password salah!', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Sampai jumpa! 👋', 'info')
    return redirect(url_for('landing'))

# ================================================================
# USER PAGES
# ================================================================
@app.route('/home')
@login_required
def home():
    u = get_current_user()
    if u['role'] == 'admin': return redirect(url_for('admin_panel'))
    conn = get_db()
    recent = conn.execute('SELECT * FROM menfess ORDER BY created_at DESC LIMIT 3').fetchall()
    reactions = {}
    for m in recent:
        rows = conn.execute('SELECT reaction_type,COUNT(*) FROM reactions WHERE menfess_id=? GROUP BY reaction_type', (m['id'],)).fetchall()
        reactions[m['id']] = {r[0]: r[1] for r in rows}
    # Wrapped feed — latest 8 entries for the home reel
    recent_wrapped = conn.execute(
        'SELECT * FROM wrapped_data ORDER BY created_at DESC LIMIT 8'
    ).fetchall()
    recent_wrapped = [dict(w) for w in recent_wrapped]
    conn.close()
    return render_template('home.html', products=get_products()[:6], recent_menfess=recent,
                           reactions=reactions, recent_wrapped=recent_wrapped)

@app.route('/shop')
@login_required
def shop():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    cat = request.args.get('cat','')
    return render_template('shop.html', products=get_products(category=cat if cat else None), active_cat=cat)

@app.route('/menfess')
@login_required
def index():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    return render_template('index.html')

@app.route('/feed')
@login_required
def feed():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    conn = get_db()
    menfess_list = conn.execute('SELECT * FROM menfess ORDER BY created_at DESC').fetchall()
    ip = get_ip(); reactions = {}
    for m in menfess_list:
        rows = conn.execute('SELECT reaction_type,COUNT(*) FROM reactions WHERE menfess_id=? GROUP BY reaction_type', (m['id'],)).fetchall()
        reactions[m['id']] = {r[0]: r[1] for r in rows}
        ur = conn.execute('SELECT reaction_type FROM reactions WHERE menfess_id=? AND ip_address=?', (m['id'],ip)).fetchone()
        reactions[m['id']]['user'] = ur[0] if ur else None
    # Wrapped feed for sidebar
    all_wrapped = conn.execute('SELECT * FROM wrapped_data ORDER BY created_at DESC LIMIT 10').fetchall()
    all_wrapped = [dict(w) for w in all_wrapped]
    conn.close()
    return render_template('feed.html', menfess_list=menfess_list, reactions=reactions, all_wrapped=all_wrapped)

@app.route('/add_menfess', methods=['POST'])
@login_required
def add_menfess():
    u = get_current_user()
    conn = get_db()
    conn.execute('INSERT INTO menfess (user_id,from_name,to_name,message) VALUES (?,?,?,?)',
                 (u['id'], request.form.get('from_name','').strip() or 'Anonim 💌',
                  request.form.get('to_name','').strip(), request.form.get('message','').strip()))
    conn.commit(); conn.close()
    flash('Menfess terkirim! 💌', 'success')
    return redirect(url_for('feed'))

@app.route('/react/<int:mid>/<rtype>')
@login_required
def react(mid, rtype):
    ip = get_ip(); conn = get_db()
    conn.execute('DELETE FROM reactions WHERE menfess_id=? AND ip_address=?', (mid,ip))
    conn.execute('INSERT INTO reactions (menfess_id,ip_address,reaction_type) VALUES (?,?,?)', (mid,ip,rtype))
    conn.commit(); conn.close()
    return redirect(url_for('feed'))

@app.route('/love-letter')
@login_required
def love_letter():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    return render_template('love_letter.html')

@app.route('/couple-quiz')
@login_required
def couple_quiz():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    return render_template('couple_quiz.html')

@app.route('/dashboard')
@login_required
def dashboard():
    u = get_current_user()
    if u['role'] == 'admin': return redirect(url_for('admin_panel'))
    conn = get_db()
    orders = conn.execute('SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC', (u['id'],)).fetchall()
    orders = [dict(o) for o in orders]
    for o in orders:
        try: o['item_list'] = json.loads(o['items_json'])
        except: o['item_list'] = []
    my_menfess = conn.execute('SELECT * FROM menfess WHERE user_id=? ORDER BY created_at DESC', (u['id'],)).fetchall()
    conn.close()
    return render_template('dashboard.html', orders=orders, my_menfess=my_menfess, user=u)

@app.route('/track/<int:oid>')
@login_required
def track_order(oid):
    u = get_current_user()
    conn = get_db()
    order = conn.execute('SELECT * FROM orders WHERE id=? AND user_id=?', (oid,u['id'])).fetchone()
    conn.close()
    if not order: flash('Pesanan tidak ditemukan!', 'error'); return redirect(url_for('dashboard'))
    order = dict(order)
    try: order['item_list'] = json.loads(order['items_json'])
    except: order['item_list'] = []
    return render_template('track_order.html', order=order)

# ================================================================
# CART & CHECKOUT
# ================================================================
@app.route('/cart')
@login_required
def cart():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    items = session.get('cart', [])
    total = sum(i['price']*i['qty'] for i in items)
    return render_template('cart.html', cart=items, total=total)

@app.route('/add_to_cart/<int:pid>')
@login_required
def add_to_cart(pid):
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    p = next((x for x in get_products() if x['id']==pid), None)
    if not p: flash('Produk tidak ditemukan!', 'error'); return redirect(url_for('shop'))
    cart = session.get('cart', [])
    ex = next((i for i in cart if i['id']==pid), None)
    if ex: ex['qty'] += 1
    else: cart.append({'id':p['id'],'name':p['name'],'price':p['price'],'img':p['img'],'qty':1})
    session['cart'] = cart; session.modified = True
    flash(f'{p["name"]} ditambahkan ke keranjang! 🛒', 'success')
    return redirect(request.referrer or url_for('shop'))

@app.route('/update_cart_ajax/<int:pid>', methods=['POST'])
def update_cart_ajax(pid):
    action = request.get_json().get('action')
    cart = session.get('cart', [])
    for item in cart:
        if item['id'] == pid:
            item['qty'] += 1 if action=='increase' else -1
            if item['qty'] <= 0: cart.remove(item)
            break
    session['cart'] = cart; session.modified = True
    total = sum(i['price']*i['qty'] for i in cart)
    return jsonify({'success':True,'updated_qty':next((i['qty'] for i in cart if i['id']==pid),0),'total':total})

@app.route('/remove_cart_ajax/<int:pid>', methods=['POST'])
def remove_cart_ajax(pid):
    cart = [i for i in session.get('cart',[]) if i['id']!=pid]
    session['cart'] = cart; session.modified = True
    return jsonify({'success':True,'total':sum(i['price']*i['qty'] for i in cart)})

@app.route('/checkout', methods=['GET','POST'])
@login_required
def checkout():
    u = get_current_user()
    if u['role'] == 'admin': return redirect(url_for('admin_panel'))
    items = session.get('cart', [])
    if not items: flash('Keranjang kosong!', 'warning'); return redirect(url_for('shop'))
    total = sum(i['price']*i['qty'] for i in items)
    if request.method == 'POST':
        for_name  = request.form.get('for_name','').strip()
        from_name = request.form.get('from_name','').strip() or 'Anonim 💌'
        address   = request.form.get('address','').strip()
        phone     = request.form.get('phone','').strip()
        message   = request.form.get('message','').strip()
        payment   = request.form.get('payment_method','transfer_bca')
        notes     = request.form.get('notes','').strip()
        if not for_name or not address:
            flash('Nama penerima dan alamat wajib diisi!', 'error')
            return render_template('checkout.html', cart=items, total=total, user=u)
        conn = get_db()
        cur = conn.execute(
            'INSERT INTO orders (user_id,items_json,total,for_name,from_name,message,address,phone,payment_method,notes) VALUES (?,?,?,?,?,?,?,?,?,?)',
            (u['id'],json.dumps(items),total,for_name,from_name,message,address,phone,payment,notes))
        oid = cur.lastrowid
        conn.commit(); conn.close()
        session.pop('cart',None); session.modified = True
        flash(f'Pesanan #{oid} berhasil dibuat! 🎉', 'success')
        return redirect(url_for('order_success', oid=oid))
    return render_template('checkout.html', cart=items, total=total, user=u)

@app.route('/order/success/<int:oid>')
@login_required
def order_success(oid):
    u = get_current_user()
    conn = get_db()
    order = conn.execute('SELECT * FROM orders WHERE id=? AND user_id=?', (oid,u['id'])).fetchone()
    conn.close()
    if not order: return redirect(url_for('dashboard'))
    order = dict(order)
    try: order_items = json.loads(order['items_json'])
    except: order_items = []
    return render_template('order_success.html', order=order, order_items=order_items, admin_wa=NOMOR_WA)

# ================================================================
# COMPATIBILITY FEATURE
# ================================================================
COMPAT_QUESTIONS = [
    {"id":"q1","text":"Seberapa cepat kamu membalas pesan?","options":["Langsung balas","Lumayan cepat","Santai, nanti kalau sempat"]},
    {"id":"q2","text":"Kalau ada masalah, kamu lebih suka...","options":["Langsung dibicarakan","Diam dulu, pikir sendiri","Cari hiburan dulu"]},
    {"id":"q3","text":"Weekend idealmu adalah...","options":["Keluar dan eksplorasi","Nonton atau main game di rumah","Seimbang keduanya"]},
    {"id":"q4","text":"Dalam hubungan, kamu prioritaskan...","options":["Kualitas waktu bersama","Kebebasan pribadi","Keduanya seimbang"]},
    {"id":"q5","text":"Soal rencana liburan, kamu tipe...","options":["Planner detail dari jauh hari","Spontan, dadakan lebih seru","Ikut aja asal bareng"]},
    {"id":"q6","text":"Cara kamu ungkapkan kasih sayang...","options":["Kata-kata & pujian","Hadiah & kejutan","Tindakan nyata & pelukan"]},
    {"id":"q7","text":"Kalau berantem, kamu biasanya...","options":["Minta maaf duluan","Tunggu yang salah minta maaf","Langsung damai, skip drama"]},
    {"id":"q8","text":"Soal keuangan dalam hubungan...","options":["Pisah, masing-masing bayar sendiri","Patungan semua","Bergantian bayar"]},
]

@app.route('/compatibility', methods=['GET','POST'])
@login_required
def compatibility():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    if request.method == 'POST':
        u = get_current_user()
        name_a      = request.form.get('name_a','').strip()
        name_b      = request.form.get('name_b','').strip()
        mbti_a      = request.form.get('mbti_a','')
        mbti_b      = request.form.get('mbti_b','')
        zodiac_a    = request.form.get('zodiac_a','')
        zodiac_b    = request.form.get('zodiac_b','')
        birth_a     = request.form.get('birth_order_a', 1)
        birth_b     = request.form.get('birth_order_b', 1)
        if not name_a or not name_b:
            flash('Nama A dan B wajib diisi!', 'error')
            return render_template('compatibility.html', questions=COMPAT_QUESTIONS, mbti_types=MBTI_TYPES, zodiacs=list(sum(ZODIAC_ELEMENTS.values(),[])))

        # Collect answers
        answers = {}
        for q in COMPAT_QUESTIONS:
            val_a = request.form.get(f'{q["id"]}_a')
            val_b = request.form.get(f'{q["id"]}_b')
            if val_a: answers[f'{q["id"]}_a'] = val_a
            if val_b: answers[f'{q["id"]}_b'] = val_b

        # Calculate scores
        answer_score    = calc_answer_score(answers)
        mbti_score      = calc_mbti_score(mbti_a, mbti_b)
        zodiac_score    = calc_zodiac_score(zodiac_a, zodiac_b)
        lifestyle_score = calc_lifestyle_score(birth_a, birth_b)
        final_score     = (answer_score * 0.5) + (mbti_score * 0.2) + (zodiac_score * 0.15) + (lifestyle_score * 0.15)
        final_score     = round(min(final_score, 100), 1)

        result_text = generate_result_text(final_score, name_a, name_b, mbti_a, mbti_b, zodiac_a, zodiac_b)

        conn = get_db()
        cur = conn.execute(
            '''INSERT INTO compatibility_results
               (user_id,name_a,name_b,mbti_a,mbti_b,zodiac_a,zodiac_b,birth_order_a,birth_order_b,
                score,answer_score,mbti_score,zodiac_score,lifestyle_score,result_text,answers_json)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (u['id'] if u else None, name_a, name_b, mbti_a, mbti_b, zodiac_a, zodiac_b,
             birth_a, birth_b, final_score, round(answer_score,1), round(mbti_score,1),
             round(zodiac_score,1), round(lifestyle_score,1), result_text, json.dumps(answers)))
        result_id = cur.lastrowid
        conn.commit(); conn.close()
        return redirect(url_for('compatibility_result', rid=result_id))

    zodiacs = ['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces']
    return render_template('compatibility.html', questions=COMPAT_QUESTIONS, mbti_types=MBTI_TYPES, zodiacs=zodiacs)

@app.route('/compatibility/result/<int:rid>')
@login_required
def compatibility_result(rid):
    conn = get_db()
    result = conn.execute('SELECT * FROM compatibility_results WHERE id=?', (rid,)).fetchone()
    conn.close()
    if not result: flash('Hasil tidak ditemukan!', 'error'); return redirect(url_for('compatibility'))
    result = dict(result)
    try: result['result_data'] = json.loads(result['result_text'])
    except: result['result_data'] = {}
    return render_template('compatibility_result.html', result=result)

# ================================================================
# WRAPPED FEATURE
# ================================================================
@app.route('/wrapped', methods=['GET','POST'])
@login_required
def wrapped():
    if get_current_user()['role'] == 'admin': return redirect(url_for('admin_panel'))
    if request.method == 'POST':
        u = get_current_user()
        name_self        = request.form.get('name_self','').strip()
        name_partner     = request.form.get('name_partner','').strip()
        first_meet       = request.form.get('first_meet','')
        first_meet_story = request.form.get('first_meet_story','').strip()
        song             = request.form.get('song','').strip()
        memory           = request.form.get('memory','').strip()
        total_chats      = int(request.form.get('total_chats', 0) or 0)
        total_calls      = int(request.form.get('total_calls', 0) or 0)
        total_fights     = int(request.form.get('total_fights', 0) or 0)
        chaotic_moment   = request.form.get('chaotic_moment','').strip()
        relationship_type= request.form.get('relationship_type','')
        final_message    = request.form.get('final_message','').strip()
        if not name_self or not name_partner:
            flash('Nama kamu dan pasangan wajib diisi!', 'error')
            return render_template('wrapped_form.html')
        conn = get_db()
        cur = conn.execute(
            '''INSERT INTO wrapped_data
               (user_id,name_self,name_partner,first_meet,first_meet_story,song,memory,
                total_chats,total_calls,total_fights,chaotic_moment,relationship_type,final_message)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (u['id'] if u else None, name_self, name_partner, first_meet, first_meet_story,
             song, memory, total_chats, total_calls, total_fights, chaotic_moment,
             relationship_type, final_message))
        wid = cur.lastrowid
        conn.commit(); conn.close()
        return redirect(url_for('wrapped_show', wid=wid))
    return render_template('wrapped_form.html')

@app.route('/wrapped/<int:wid>')
@login_required
def wrapped_show(wid):
    conn = get_db()
    data = conn.execute('SELECT * FROM wrapped_data WHERE id=?', (wid,)).fetchone()
    conn.close()
    if not data: flash('Data tidak ditemukan!', 'error'); return redirect(url_for('wrapped'))
    return render_template('wrapped_show.html', data=dict(data))

# ================================================================
# ADMIN PANEL
# ================================================================
@app.route('/admin')
@admin_required
def admin_panel():
    conn = get_db()
    stats = {
        'users':    conn.execute("SELECT COUNT(*) FROM users WHERE role='user'").fetchone()[0],
        'orders':   conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        'pending':  conn.execute("SELECT COUNT(*) FROM orders WHERE status='pending'").fetchone()[0],
        'revenue':  conn.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE status NOT IN ('cancelled','pending')").fetchone()[0],
        'menfess':  conn.execute("SELECT COUNT(*) FROM menfess").fetchone()[0],
        'products': conn.execute("SELECT COUNT(*) FROM products WHERE is_active=1").fetchone()[0],
    }
    all_orders = conn.execute('SELECT o.*,u.username,u.email FROM orders o JOIN users u ON o.user_id=u.id ORDER BY o.created_at DESC').fetchall()
    all_orders = [dict(o) for o in all_orders]
    for o in all_orders:
        try: o['item_list'] = json.loads(o['items_json'])
        except: o['item_list'] = []
    all_menfess = conn.execute('SELECT m.*,u.username FROM menfess m LEFT JOIN users u ON m.user_id=u.id ORDER BY m.created_at DESC').fetchall()
    reactions = {}
    for m in all_menfess:
        rows = conn.execute('SELECT reaction_type,COUNT(*) FROM reactions WHERE menfess_id=? GROUP BY reaction_type', (m['id'],)).fetchall()
        reactions[m['id']] = {r[0]: r[1] for r in rows}
    all_users = conn.execute(
        """SELECT u.*,COUNT(DISTINCT o.id) AS order_count,COUNT(DISTINCT mf.id) AS menfess_count,
           COALESCE(SUM(o.total),0) AS total_spent
           FROM users u LEFT JOIN orders o ON u.id=o.user_id LEFT JOIN menfess mf ON u.id=mf.user_id
           GROUP BY u.id ORDER BY u.created_at DESC""").fetchall()
    recent_activity = []
    for o in conn.execute('SELECT o.id,u.username,o.total,o.created_at FROM orders o JOIN users u ON o.user_id=u.id ORDER BY o.created_at DESC LIMIT 5').fetchall():
        recent_activity.append({'type':'order','description':f'Pesanan #{o["id"]} dari {o["username"]} — Rp {format_number(o["total"])}','created_at':o['created_at']})
    for u in conn.execute("SELECT * FROM users WHERE role='user' ORDER BY created_at DESC LIMIT 5").fetchall():
        recent_activity.append({'type':'register','description':f'User baru: {u["username"]}','created_at':u['created_at']})
    for m in conn.execute('SELECT * FROM menfess ORDER BY created_at DESC LIMIT 5').fetchall():
        recent_activity.append({'type':'menfess','description':f'Menfess baru untuk {m["to_name"]}','created_at':m['created_at']})
    recent_activity.sort(key=lambda x: x['created_at'], reverse=True)
    conn.close()
    return render_template('admin.html', stats=stats, all_orders=all_orders, all_menfess=all_menfess,
        reactions=reactions, all_users=all_users, recent_activity=recent_activity[:10])

@app.route('/admin/update_order/<int:oid>', methods=['POST'])
@admin_required
def admin_update_order(oid):
    status = request.form.get('status')
    conn = get_db()
    conn.execute("UPDATE orders SET status=?,updated_at=datetime('now') WHERE id=?", (status,oid))
    conn.commit(); conn.close()
    flash(f'Status pesanan #{oid} diupdate!', 'success')
    return redirect(url_for('admin_panel')+'#tab-orders')

@app.route('/admin/delete_order/<int:oid>')
@admin_required
def admin_delete_order(oid):
    conn = get_db()
    conn.execute('DELETE FROM orders WHERE id=?', (oid,))
    conn.commit(); conn.close()
    flash('Pesanan dihapus!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/delete_menfess/<int:mid>')
@admin_required
def admin_delete_menfess(mid):
    conn = get_db()
    conn.execute('DELETE FROM menfess WHERE id=?', (mid,))
    conn.commit(); conn.close()
    flash('Menfess dihapus!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/products')
@admin_required
def admin_products():
    return render_template('admin_products.html', products=get_products(active_only=False))

@app.route('/admin/add_product', methods=['POST'])
@admin_required
def add_product():
    name=request.form.get('name','').strip(); price=int(request.form.get('price',0))
    desc=request.form.get('desc','').strip(); img=request.form.get('img','default.jpg').strip() or 'default.jpg'
    stock=int(request.form.get('stock',99)); category=request.form.get('category','lainnya')
    if not name or price<=0: flash('Nama dan harga wajib diisi!','error'); return redirect(url_for('admin_products'))
    conn=get_db(); conn.execute('INSERT INTO products (name,price,desc,img,stock,category) VALUES (?,?,?,?,?,?)',(name,price,desc,img,stock,category)); conn.commit(); conn.close()
    flash(f'Produk "{name}" ditambahkan!','success'); return redirect(url_for('admin_products'))

@app.route('/admin/edit_product/<int:pid>', methods=['POST'])
@admin_required
def edit_product(pid):
    conn=get_db()
    conn.execute('UPDATE products SET name=?,price=?,desc=?,img=?,stock=?,category=?,is_active=? WHERE id=?',
                 (request.form.get('name'),int(request.form.get('price',0)),request.form.get('desc',''),
                  request.form.get('img','default.jpg') or 'default.jpg',int(request.form.get('stock',99)),
                  request.form.get('category','lainnya'),int(request.form.get('is_active',1)),pid))
    conn.commit(); conn.close(); flash('Produk diupdate!','success'); return redirect(url_for('admin_products'))

@app.route('/admin/delete_product/<int:pid>')
@admin_required
def delete_product(pid):
    conn=get_db(); conn.execute('UPDATE products SET is_active=0 WHERE id=?',(pid,)); conn.commit(); conn.close()
    flash('Produk dinonaktifkan!','success'); return redirect(url_for('admin_products'))

@app.route('/admin/ban_user/<int:uid>')
@admin_required
def ban_user(uid):
    conn=get_db(); conn.execute("DELETE FROM users WHERE id=? AND role!='admin'",(uid,)); conn.commit(); conn.close()
    flash('User dihapus!','success'); return redirect(url_for('admin_panel'))

# ================================================================
# ADMIN COMPATIBILITY MANAGEMENT
# ================================================================
@app.route('/admin/compatibility')
@admin_required
def admin_compatibility():
    min_score = request.args.get('min_score', 0, type=float)
    max_score = request.args.get('max_score', 100, type=float)
    conn = get_db()
    results = conn.execute(
        '''SELECT cr.*,u.username FROM compatibility_results cr
           LEFT JOIN users u ON cr.user_id=u.id
           WHERE cr.score>=? AND cr.score<=?
           ORDER BY cr.created_at DESC''',
        (min_score, max_score)).fetchall()
    conn.close()
    results = [dict(r) for r in results]
    for r in results:
        try: r['result_data'] = json.loads(r['result_text'])
        except: r['result_data'] = {}
    return render_template('admin_compatibility.html', results=results, min_score=min_score, max_score=max_score)

@app.route('/admin/compatibility/delete/<int:rid>')
@admin_required
def admin_delete_compatibility(rid):
    conn = get_db()
    conn.execute('DELETE FROM compatibility_results WHERE id=?', (rid,))
    conn.commit(); conn.close()
    flash('Hasil dihapus!', 'success')
    return redirect(url_for('admin_compatibility'))

# ================================================================
# ADMIN WRAPPED MANAGEMENT
# ================================================================
@app.route('/admin/wrapped')
@admin_required
def admin_wrapped():
    conn = get_db()
    all_wrapped = conn.execute(
        'SELECT w.*,u.username FROM wrapped_data w LEFT JOIN users u ON w.user_id=u.id ORDER BY w.created_at DESC'
    ).fetchall()
    conn.close()
    return render_template('admin_wrapped.html', all_wrapped=all_wrapped)

@app.route('/admin/wrapped/delete/<int:wid>')
@admin_required
def admin_delete_wrapped(wid):
    conn = get_db()
    conn.execute('DELETE FROM wrapped_data WHERE id=?', (wid,))
    conn.commit(); conn.close()
    flash('Data wrapped dihapus!', 'success')
    return redirect(url_for('admin_wrapped'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)