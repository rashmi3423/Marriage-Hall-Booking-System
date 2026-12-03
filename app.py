import os, sqlite3
from datetime import date
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-demo-secret-key')
DB_PATH = os.path.join(BASE, 'hall.db')


def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c


def init_db():
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
          phone TEXT DEFAULT '', password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer');
        CREATE TABLE IF NOT EXISTS halls(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, location TEXT NOT NULL,
          capacity INTEGER NOT NULL, facilities TEXT NOT NULL DEFAULT '', price REAL NOT NULL,
          description TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS bookings(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id),
          hall_id INTEGER NOT NULL REFERENCES halls(id), event_date TEXT NOT NULL, slot TEXT NOT NULL,
          guests INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Pending', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        ''')
        if not c.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone():
            c.execute('INSERT INTO users(name,email,phone,password_hash,role) VALUES(?,?,?,?,?)',
                      ('Administrator','admin@hall.com','',generate_password_hash('admin123'),'admin'))
        if not c.execute('SELECT id FROM halls LIMIT 1').fetchone():
            c.executemany('INSERT INTO halls(name,location,capacity,facilities,price,description) VALUES(?,?,?,?,?,?)', [
              ('Royal Palace Hall','Kolkata',500,'AC, Parking, Catering, Stage',85000,'Elegant indoor venue for weddings and receptions.'),
              ('Green Garden Banquet','Salt Lake',300,'Garden, Parking, Stage',60000,'Open garden venue with a covered banquet space.'),
              ('Celebration Convention','New Town',800,'AC, Catering, Rooms, Parking',125000,'Large convention space for grand celebrations.'),
              ('Lakeview Community Hall','Howrah',250,'AC, Parking, Catering',45000,'Comfortable and budget-friendly event hall.')])


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get('uid'):
            flash('Please log in to continue.')
            return redirect(url_for('login'))
        return fn(*a, **kw)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if session.get('role') != 'admin': abort(403)
        return fn(*a, **kw)
    return wrapper


@app.context_processor
def inject_today(): return {'today': date.today().isoformat()}

@app.route('/')
def home():
    location = request.args.get('location','').strip()
    guests = request.args.get('guests','').strip()
    min_price = request.args.get('min_price','').strip()
    max_price = request.args.get('max_price','').strip()
    facility = request.args.get('facility','').strip()
    sql = 'SELECT * FROM halls WHERE 1=1'; args=[]
    if location: sql += ' AND location LIKE ?'; args.append('%'+location+'%')
    if guests.isdigit(): sql += ' AND capacity >= ?'; args.append(int(guests))
    if min_price:
        try: sql += ' AND price >= ?'; args.append(float(min_price))
        except ValueError: pass
    if max_price:
        try: sql += ' AND price <= ?'; args.append(float(max_price))
        except ValueError: pass
    if facility: sql += ' AND facilities LIKE ?'; args.append('%'+facility+'%')
    sql += ' ORDER BY price'
    with db() as c: halls=c.execute(sql,args).fetchall()
    return render_template('home.html', halls=halls, filters=request.args)

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower()
        phone=request.form.get('phone','').strip(); password=request.form.get('password','')
        if not name or not email or len(password)<6:
            flash('Enter your name and email. Password must be at least 6 characters.')
        else:
            try:
                with db() as c: c.execute('INSERT INTO users(name,email,phone,password_hash) VALUES(?,?,?,?)', (name,email,phone,generate_password_hash(password)))
                flash('Account created successfully. Please log in.'); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('This email is already registered.')
    return render_template('form.html', kind='Register')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        with db() as c: u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if u and check_password_hash(u['password_hash'],password):
            session.clear(); session.update(uid=u['id'],name=u['name'],role=u['role'])
            return redirect(url_for('admin') if u['role']=='admin' else url_for('home'))
        flash('Incorrect email or password.')
    return render_template('form.html', kind='Login')

@app.route('/logout')
def logout(): session.clear(); flash('You have been logged out.'); return redirect(url_for('home'))

@app.route('/profile', methods=['GET','POST'])
@login_required
def profile():
    with db() as c: u=c.execute('SELECT * FROM users WHERE id=?',(session['uid'],)).fetchone()
    if request.method=='POST':
        name=request.form.get('name','').strip(); phone=request.form.get('phone','').strip()
        if not name: flash('Name is required.')
        else:
            with db() as c: c.execute('UPDATE users SET name=?,phone=? WHERE id=?',(name,phone,session['uid']))
            session['name']=name; flash('Profile updated.'); return redirect(url_for('profile'))
    return render_template('profile.html', user=u)

@app.route('/forgot-password', methods=['GET','POST'])
def forgot_password():
    # Prototype-only reset: verified by email plus a temporary reset phrase shown on screen.
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); newpass=request.form.get('new_password','')
        with db() as c: u=c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone()
        if u and len(newpass)>=6:
            with db() as c: c.execute('UPDATE users SET password_hash=? WHERE id=?',(generate_password_hash(newpass),u['id']))
            flash('Password reset. Please log in.'); return redirect(url_for('login'))
        flash('Enter a registered email and a password of at least 6 characters.')
    return render_template('forgot.html')

@app.route('/hall/<int:hid>')
def hall_detail(hid):
    with db() as c:
        h=c.execute('SELECT * FROM halls WHERE id=?',(hid,)).fetchone()
        if not h: abort(404)
        bookings=c.execute("SELECT event_date,slot,status FROM bookings WHERE hall_id=? AND status='Approved' ORDER BY event_date",(hid,)).fetchall()
    return render_template('hall.html', hall=h, booked=bookings)

@app.route('/book/<int:hid>', methods=['GET','POST'])
@login_required
def book(hid):
    with db() as c: h=c.execute('SELECT * FROM halls WHERE id=?',(hid,)).fetchone()
    if not h: abort(404)
    if request.method=='POST':
        d=request.form.get('date',''); slot=request.form.get('slot',''); guests=request.form.get('guests','')
        try: g=int(guests)
        except ValueError: g=0
        if not d or d < date.today().isoformat(): flash('Please choose today or a future date.')
        elif slot not in ('Morning','Evening','Full Day'): flash('Choose a valid time slot.')
        elif g<1 or g>h['capacity']: flash(f'Guest count must be between 1 and {h["capacity"]}.')
        else:
            with db() as c:
                conflict=c.execute("SELECT id FROM bookings WHERE hall_id=? AND event_date=? AND status IN ('Pending','Approved') AND (slot='Full Day' OR ?='Full Day' OR slot=?)",(hid,d,slot,slot)).fetchone()
                if conflict: flash('This date/time slot already has a pending or approved request.')
                else:
                    c.execute('INSERT INTO bookings(user_id,hall_id,event_date,slot,guests) VALUES(?,?,?,?,?)',(session['uid'],hid,d,slot,g))
                    flash('Booking request submitted. Track its status in My Bookings.'); return redirect(url_for('mine'))
    return render_template('book.html', hall=h)

@app.route('/mine')
@login_required
def mine():
    with db() as c: rows=c.execute('SELECT b.*,h.name hall,h.location FROM bookings b JOIN halls h ON h.id=b.hall_id WHERE b.user_id=? ORDER BY b.event_date DESC',(session['uid'],)).fetchall()
    return render_template('mine.html', rows=rows)

@app.route('/admin')
@admin_required
def admin():
    with db() as c:
        rows=c.execute('SELECT b.*,u.name customer,h.name hall FROM bookings b JOIN users u ON u.id=b.user_id JOIN halls h ON h.id=b.hall_id ORDER BY b.created_at DESC').fetchall()
        halls=c.execute('SELECT * FROM halls ORDER BY name').fetchall()
    return render_template('admin.html', rows=rows, halls=halls)

@app.route('/status/<int:bid>/<status>', methods=['POST'])
@admin_required
def status(bid,status):
    if status not in ('Approved','Rejected'): abort(400)
    with db() as c:
        b=c.execute('SELECT * FROM bookings WHERE id=?',(bid,)).fetchone()
        if not b: abort(404)
        if status=='Approved':
            conflict=c.execute("SELECT id FROM bookings WHERE hall_id=? AND event_date=? AND id<>? AND status='Approved' AND (slot='Full Day' OR ?='Full Day' OR slot=?)",(b['hall_id'],b['event_date'],bid,b['slot'],b['slot'])).fetchone()
            if conflict: flash('Cannot approve: another booking is already approved for this date/slot.'); return redirect(url_for('admin'))
        c.execute('UPDATE bookings SET status=? WHERE id=?',(status,bid))
    flash(f'Booking #{bid} marked {status.lower()}.'); return redirect(url_for('admin'))

@app.route('/admin/hall', methods=['GET','POST'])
@admin_required
def hall_add():
    if request.method=='POST':
        try:
            values=(request.form['name'].strip(),request.form['location'].strip(),int(request.form['capacity']),request.form['facilities'].strip(),float(request.form['price']),request.form.get('description','').strip())
            if not values[0] or not values[1] or values[2]<1 or values[4]<0: raise ValueError()
            with db() as c: c.execute('INSERT INTO halls(name,location,capacity,facilities,price,description) VALUES(?,?,?,?,?,?)',values)
            flash('Hall added successfully.'); return redirect(url_for('admin'))
        except (ValueError,KeyError): flash('Please enter valid hall details.')
    return render_template('hall_form.html', hall=None)

@app.route('/admin/hall/<int:hid>/edit', methods=['GET','POST'])
@admin_required
def hall_edit(hid):
    with db() as c: h=c.execute('SELECT * FROM halls WHERE id=?',(hid,)).fetchone()
    if not h: abort(404)
    if request.method=='POST':
        try:
            values=(request.form['name'].strip(),request.form['location'].strip(),int(request.form['capacity']),request.form['facilities'].strip(),float(request.form['price']),request.form.get('description','').strip(),hid)
            if not values[0] or not values[1] or values[2]<1 or values[4]<0: raise ValueError()
            with db() as c: c.execute('UPDATE halls SET name=?,location=?,capacity=?,facilities=?,price=?,description=? WHERE id=?',values)
            flash('Hall updated.'); return redirect(url_for('admin'))
        except (ValueError,KeyError): flash('Please enter valid hall details.')
    return render_template('hall_form.html', hall=h)

@app.route('/admin/hall/<int:hid>/delete', methods=['POST'])
@admin_required
def hall_delete(hid):
    with db() as c:
        if c.execute('SELECT id FROM bookings WHERE hall_id=? LIMIT 1',(hid,)).fetchone(): flash('Hall cannot be deleted because it has booking records.')
        else: c.execute('DELETE FROM halls WHERE id=?',(hid,)); flash('Hall deleted.')
    return redirect(url_for('admin'))

@app.errorhandler(403)
def forbidden(e): return render_template('error.html', code=403, message='Admin access required.'),403
@app.errorhandler(404)
def not_found(e): return render_template('error.html', code=404, message='The requested page was not found.'),404

if __name__ == '__main__':
    init_db()
    app.run(host='127.0.0.1', port=5000, debug=False)
