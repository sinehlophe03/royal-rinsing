from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import os

# ------------------ Config ------------------
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///royalrinse.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Admin credentials (as requested)
ADMIN_USER = 'admin'
ADMIN_PASS = '1234'

db = SQLAlchemy(app)

# ------------------ Models ------------------
class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    email = db.Column(db.String(120))
    car_make = db.Column(db.String(80))
    car_model = db.Column(db.String(80))
    service = db.Column(db.String(80), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected, completed

    def serialize(self):
        return {
            'id': self.id,
            'customer_name': self.customer_name,
            'phone': self.phone,
            'email': self.email,
            'car_make': self.car_make,
            'car_model': self.car_model,
            'service': self.service,
            'date': self.date.isoformat(),
            'time': self.time,
            'address': self.address,
            'notes': self.notes,
            'status': self.status
        }

# ------------------ Helpers ------------------
DEFAULT_SLOTS = ['08:00','09:00','10:00','11:00','12:00','13:00','14:00','15:00','16:00']

def available_slots_for(date_str):
    try:
        d = datetime.strptime(date_str, '%Y-%m-%d').date()
    except Exception:
        return []
    bookings = Booking.query.filter_by(date=d).all()
    taken = [b.time for b in bookings]
    available = [s for s in DEFAULT_SLOTS if s not in taken]
    return available

# ------------------ Routes ------------------
@app.context_processor
def inject_now():
    return {'current_year': datetime.utcnow().year}

@app.route('/')
def index():
    services = [
        {'id':'basic','title':'Basic Rinse','price':'$15','desc':'Exterior wash & dry'},
        {'id':'deluxe','title':'Deluxe Rinse','price':'$25','desc':'Exterior + interior vacuum'},
        {'id':'royal','title':'Royal Rinse','price':'$50','desc':'Full detail: wax, polish, interior deep clean'}
    ]
    contact = {'phone':'76716978','email':'royalrinse07@gmail.com','location':'Mbabane, Sdwashini'}
    return render_template('index.html', services=services, contact=contact)

@app.route('/services')
def services():
    services = [
        {'id':'basic','title':'Basic Rinse','price':'$15','desc':'Exterior wash & dry'},
        {'id':'deluxe','title':'Deluxe Rinse','price':'$25','desc':'Exterior + interior vacuum'},
        {'id':'royal','title':'Royal Rinse','price':'$50','desc':'Full detail: wax, polish, interior deep clean'}
    ]
    return render_template('services.html', services=services)

@app.route('/book')
def book():
    pre = request.args.get('service','basic')
    return render_template('book.html', preservice=pre)

@app.route('/api/slots')
def api_slots():
    date_str = request.args.get('date')
    slots = available_slots_for(date_str)
    return jsonify({'slots': slots})

@app.route('/api/book', methods=['POST'])
def api_book():
    data = request.json or request.form
    date_str = data.get('date')
    time_str = data.get('time')
    if not (data.get('customer_name') and data.get('phone') and date_str and time_str and data.get('address')):
        return jsonify({'ok':False, 'error':'missing required fields'}), 400
    try:
        d = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'ok':False, 'error':'invalid date format'}), 400
    if time_str not in available_slots_for(date_str):
        return jsonify({'ok':False, 'error':'selected slot not available'}), 409
    booking = Booking(
        customer_name=data.get('customer_name'),
        phone=data.get('phone'),
        email=data.get('email'),
        car_make=data.get('car_make'),
        car_model=data.get('car_model'),
        service=data.get('service'),
        date=d,
        time=time_str,
        address=data.get('address'),
        notes=data.get('notes')
    )
    db.session.add(booking)
    db.session.commit()
    return jsonify({'ok':True, 'booking':booking.serialize()})

@app.route('/schedule')
def schedule():
    date_str = request.args.get('date')
    if date_str:
        try:
            selected = datetime.strptime(date_str, '%Y-%m-%d').date()
        except:
            selected = date.today()
    else:
        selected = date.today()
    bookings = Booking.query.filter_by(date=selected).order_by(Booking.time).all()
    return render_template('schedule.html', bookings=bookings, today=selected)

# Admin pages
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        if user==ADMIN_USER and pw==ADMIN_PASS:
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials','danger')
    return render_template('admin_login.html')

@app.route('/admin')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    bookings = Booking.query.order_by(Booking.date.desc(), Booking.time).all()
    return render_template('admin.html', bookings=bookings)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('index'))

@app.route('/admin/action/<int:bid>', methods=['POST'])
def admin_action(bid):
    if not session.get('admin'):
        return jsonify({'ok':False}), 403
    action = request.form.get('action')
    b = Booking.query.get_or_404(bid)
    if action == 'approve':
        b.status = 'approved'
    elif action == 'reject':
        b.status = 'rejected'
    elif action == 'complete':
        b.status = 'completed'
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    if not os.path.exists('royalrinse.db'):
        db.create_all()
        print('Database created.')
    app.run(debug=True)
