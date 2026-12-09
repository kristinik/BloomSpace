import os, sqlite3, secrets
from functools import wraps
from flask import Flask, g, session, request, redirect, url_for, render_template, flash, jsonify, abort
from werkzeug.security import generate_password_hash, check_password_hash
from patterns import *
from checkout import validate_checkout
app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY', secrets.token_hex(32)), DATABASE=os.environ.get('BLOOM_DB', os.path.join(app.root_path,'bloom.db')))
EVENTS=['Весілля','День народження','День Валентина','Похорони','Універсальні']
FLOWERS={'Троянда':85,'Півонія':130,'Тюльпан':55,'Хризантема':65}
PACK={'Без упаковки':0,'Крафт':60,'Преміум':150}
DECOR={'Без декору':0,'Стрічка':30,'Листівка':50}
STATUSES=['Нове','У роботі','Готове','Виконане','Скасоване']
def db():
    if 'db' not in g:
        g.db=sqlite3.connect(app.config['DATABASE']); g.db.row_factory=sqlite3.Row; g.db.execute('PRAGMA foreign_keys=ON')
    return g.db
@app.teardown_appcontext
def close(e):
    if 'db' in g: g.db.close()
def init():
    d=db(); d.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,email TEXT UNIQUE,password TEXT,role TEXT DEFAULT 'client',card TEXT DEFAULT 'bonus',points INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS salons(id INTEGER PRIMARY KEY,name TEXT,address TEXT);
CREATE TABLE IF NOT EXISTS bouquets(id INTEGER PRIMARY KEY,name TEXT,event TEXT,price INTEGER,description TEXT,active INTEGER DEFAULT 1);
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),salon_id INTEGER REFERENCES salons(id),details TEXT,delivery TEXT,address TEXT,total INTEGER,bonus INTEGER,status TEXT DEFAULT 'Нове',created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),message TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);''')
    existing = {r['name'] for r in d.execute('PRAGMA table_info(orders)')}
    for column in ('contact_name', 'phone', 'city', 'comment'):
        if column not in existing:
            d.execute(f"ALTER TABLE orders ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
    d.commit()
    if not d.execute('SELECT 1 FROM users').fetchone():
        d.execute('INSERT INTO users(name,email,password,role) VALUES (?,?,?,?)',('Адміністратор','admin@bloom.local',generate_password_hash('Admin123!'),'admin'))
        d.execute('INSERT INTO users(name,email,password) VALUES (?,?,?)',('Демо клієнт','client@bloom.local',generate_password_hash('Client123!')))
        d.executemany('INSERT INTO salons(name,address) VALUES (?,?)',[('BloomSpace Центр','Львів, вул. Городоцька, 10'),('BloomSpace Парк','Львів, вул. Стрийська, 25')])
        d.executemany('INSERT INTO bouquets(name,event,price,description) VALUES (?,?,?,?)',[('Ніжність','Весілля',1450,'Білі троянди та еустоми'),('Сонячний день','День народження',950,'Яскраві сезонні квіти'),('Amour','День Валентина',1250,'Червоні троянди'),('Світла пам’ять','Похорони',850,'Білі хризантеми'),('Весняний ранок','Універсальні',750,'Рожеві тюльпани')]); d.commit()
    d.execute("CREATE TABLE IF NOT EXISTS migrations(name TEXT PRIMARY KEY)")
    if not d.execute("SELECT 1 FROM migrations WHERE name='catalog_v2'").fetchone():
        d.executemany("INSERT INTO bouquets(name,event,price,description) VALUES (?,?,?,?)", [('Біла симфонія', 'Весілля', 1850, 'Білі троянди та зелень'), ('Перлинна мрія', 'Весілля', 2100, 'Ніжні півонії'), ('Ранкова роса', 'Весілля', 1650, 'Пастельні квіти'), ('Свято барв', 'День народження', 1100, 'Мікс сезонних квітів'), ('Персиковий сад', 'День народження', 1350, 'Персикові троянди'), ('Яскравий комплімент', 'День народження', 890, 'Кольорові тюльпани'), ('Любов', 'День Валентина', 1950, 'Червоні троянди'), ('Рожевий поцілунок', 'День Валентина', 1200, 'Рожеві троянди'), ('Серце', 'День Валентина', 2400, 'Велика композиція троянд'), ('Тиха згадка', 'Похорони', 1050, 'Білі квіти та зелень'), ('Вічна пам’ять', 'Похорони', 1500, 'Світла композиція'), ('Спокій', 'Похорони', 990, 'Білі хризантеми'), ('Лавандовий вечір', 'Універсальні', 1150, 'Фіолетові сезонні квіти'), ('Півонієва хмара', 'Універсальні', 1750, 'Рожеві півонії'), ('Маленька радість', 'Універсальні', 650, 'Сезонний мікс'), ('Сад мрій', 'Універсальні', 1450, 'Пастельна композиція'), ('Теплий день', 'Універсальні', 950, 'Жовті квіти'), ('Романтика', 'Універсальні', 1550, 'Троянди та зелень'), ('Квіткова казка', 'Універсальні', 1900, 'Великий сезонний мікс')])
        d.execute("INSERT INTO migrations VALUES ('catalog_v2')"); d.commit()
@app.before_request
def load():
    g.user=db().execute('SELECT * FROM users WHERE id=?',(session.get('uid'),)).fetchone()
    if request.method in ('POST','PATCH','DELETE') and (not session.get('csrf') or request.form.get('csrf',request.headers.get('X-CSRF-Token')) != session.get('csrf')): abort(403)
    if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
def auth(admin=False):
    def deco(fn):
        @wraps(fn)
        def inner(*a,**kw):
            if not g.user: return (jsonify(error='Unauthorized'),401) if request.path.startswith('/api/') else redirect('/login')
            if admin and g.user['role']!='admin': abort(403)
            return fn(*a,**kw)
        return inner
    return deco
def notify(uid,msg):
    p=EventPublisher(); p.subscribe(DatabaseObserver(db())); p.publish(uid,msg)
def rows(sql,args=()): return db().execute(sql,args).fetchall()
@app.route('/')
def home():
    event=request.args.get('event',''); q=request.args.get('q',''); items=rows('SELECT * FROM bouquets WHERE active=1 AND (?="" OR event=?) AND name LIKE ?', (event,event,'%'+q+'%'))
    return render_template('home.html',items=items,events=EVENTS,event=event,q=q)
@app.route('/login',methods=['GET','POST'])
@app.route('/register',methods=['GET','POST'])
def login():
    reg=request.path=='/register'
    if request.method=='POST':
        email=request.form['email'].strip().lower(); password=request.form['password']; name=request.form.get('name','').strip()
        if reg:
            if not name or '@' not in email or len(password)<8: flash('Заповніть поля; пароль від 8 символів'); return render_template('login.html',reg=reg)
            try:
                cur=db().execute('INSERT INTO users(name,email,password) VALUES (?,?,?)',(name,email,generate_password_hash(password))); db().commit(); session['uid']=cur.lastrowid; return redirect('/')
            except sqlite3.IntegrityError: flash('Email вже зареєстровано')
        else:
            u=db().execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
            if u and check_password_hash(u['password'],password): session['uid']=u['id']; return redirect('/account')
            flash('Неправильний email або пароль')
    return render_template('login.html',reg=reg)
@app.post('/logout')
def logout(): session.clear(); return redirect('/')
def create_order(data):
    name, phone, delivery, city, address, comment = validate_checkout(data, DELIVERY)
    if data.get('bouquet'):
        b=db().execute('SELECT * FROM bouquets WHERE id=? AND active=1',(data['bouquet'],)).fetchone()
        if not b: raise ValueError('Букет недоступний')
        bouquet=Bouquet(b['name'],b['price'])
    else:
        builder=BouquetBuilder()
        for name,price in FLOWERS.items():
            n=int(data.get(name,0));
            if not 0<=n<=100: raise ValueError('Кількість від 0 до 100')
            builder.add(name,price,n)
        bouquet=builder.build()
    for options,key in [(PACK,'pack'),(DECOR,'decor')]:
        label=data.get(key,next(iter(options))); price=options[label]
        if price: bouquet=BouquetDecorator(bouquet,label,price)
    salon=int(data['salon'])
    if not rows('SELECT id FROM salons WHERE id=?',(salon,)): raise ValueError('Невідомий салон')
    total,bonus=CARDS[g.user['card']].calculate(bouquet.cost(),DELIVERY[delivery].cost())
    cur=db().execute('INSERT INTO orders(user_id,salon_id,details,delivery,address,total,bonus,contact_name,phone,city,comment) VALUES (?,?,?,?,?,?,?,?,?,?,?)',(g.user['id'],salon,bouquet.description(),delivery,address,total,bonus,name,phone,city,comment)); notify(g.user['id'],f'Замовлення №{cur.lastrowid} прийнято'); db().commit(); return cur.lastrowid
@app.route('/order',methods=['GET','POST'])
@auth()
def order():
    if request.method=='POST':
        try: create_order(request.form); flash('Замовлення оформлено'); return redirect('/account')
        except (ValueError,KeyError,TypeError) as e: db().rollback(); flash(str(e))
    return render_template('order.html',items=rows('SELECT * FROM bouquets WHERE active=1'),selected=request.form.get('bouquet',request.args.get('bouquet','')),form=request.form,flowers=FLOWERS,pack=PACK,decor=DECOR,delivery=DELIVERY,salons=rows('SELECT * FROM salons'))
@app.get('/account')
@auth()
def account(): return render_template('account.html',orders=rows('SELECT orders.*,salons.name salon FROM orders JOIN salons ON salons.id=salon_id WHERE user_id=? ORDER BY orders.id DESC',(g.user['id'],)),notes=rows('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC',(g.user['id'],)))
@app.route('/admin',methods=['GET','POST'])
@auth(True)
def admin():
    if request.method=='POST':
        f=request.form; action=f['action']; d=db()
        try:
            if action=='bouquet':
                price=int(f['price']); assert price>0 and f['event'] in EVENTS and f['name'].strip()
                d.execute('INSERT INTO bouquets(name,event,price,description) VALUES (?,?,?,?)',(f['name'],f['event'],price,f['description']))
                for u in rows("SELECT id FROM users WHERE role='client'"): notify(u['id'],'Новинка: '+f['name'])
            elif action=='toggle': d.execute('UPDATE bouquets SET active=1-active WHERE id=?',(f['id'],))
            elif action=='salon':
                assert f['name'].strip() and f['address'].strip(); d.execute('INSERT INTO salons(name,address) VALUES (?,?)',(f['name'],f['address']))
            elif action=='card':
                assert f['card'] in CARDS; d.execute("UPDATE users SET card=? WHERE id=? AND role='client'",(f['card'],f['id'])); notify(f['id'],'Ваша картка: '+f['card'])
            elif action=='status': update_status(f['id'],f['status'])
            d.commit(); flash('Збережено')
        except (ValueError,KeyError,AssertionError) as e: d.rollback(); flash(str(e) or 'Некоректні дані')
        return redirect('/admin')
    return render_template('admin.html',items=rows('SELECT * FROM bouquets'),events=EVENTS,orders=rows('SELECT orders.*,users.name client FROM orders JOIN users ON users.id=user_id ORDER BY orders.id DESC'),users=rows("SELECT * FROM users WHERE role='client'"),salons=rows('SELECT * FROM salons'),statuses=STATUSES,cards=CARDS)
def update_status(oid,status):
    o=db().execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone()
    if not o or status not in STATUSES: raise ValueError('Некоректний статус')
    if o['status'] in ('Виконане','Скасоване') or status==o['status']: return
    db().execute('UPDATE orders SET status=? WHERE id=?',(status,oid)); notify(o['user_id'],f'Замовлення №{oid}: {status}')
    if status=='Виконане':
        db().execute('UPDATE users SET points=points+? WHERE id=?',(o['bonus'],o['user_id'])); notify(o['user_id'],f'Нараховано бонусів: {o["bonus"]}')
@app.get('/api/bouquets')
def api_bouquets(): return jsonify([dict(x) for x in rows('SELECT * FROM bouquets WHERE active=1')])
@app.route('/api/orders',methods=['GET','POST'])
@auth()
def api_orders():
    if request.method=='POST':
        try: return jsonify(id=create_order(request.get_json() or {})),201
        except (ValueError,KeyError,TypeError) as e: db().rollback(); return jsonify(error=str(e)),400
    return jsonify([dict(x) for x in rows('SELECT * FROM orders WHERE user_id=?',(g.user['id'],))])
@app.patch('/api/orders/<int:oid>')
@auth(True)
def api_status(oid):
    try: update_status(oid,(request.get_json() or {})['status']); db().commit(); return jsonify(ok=True)
    except (ValueError,KeyError) as e: return jsonify(error=str(e)),400
@app.get('/api/session')
def api_session(): return jsonify(csrf=session['csrf'])
with app.app_context(): init()
if __name__=='__main__': app.run()
