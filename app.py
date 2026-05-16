from flask import Flask, render_template, request, redirect, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import json

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///notes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = "super_secret_key_change_this"

db = SQLAlchemy(app)

# ======================
# MODELS
# ======================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)

    entries = db.relationship('Entry', backref='user', lazy=True)


class Entry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.Text, nullable=False)
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


# ======================
# AUTH ROUTES
# ======================

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        existing_user = User.query.filter_by(username=request.form['username']).first()

        if existing_user:
            return "Username already exists"

        hashed_pw = generate_password_hash(request.form['password'])

        new_user = User(
            username=request.form['username'],
            password_hash=hashed_pw
        )

        db.session.add(new_user)
        db.session.commit()

        return redirect('/login')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()

        if user and check_password_hash(user.password_hash, request.form['password']):
            session['user_id'] = user.id
            return redirect('/')

        return "Invalid credentials"

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect('/login')


# ======================
# MAIN APP
# ======================

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')

    entries = Entry.query.filter_by(user_id=session['user_id']) \
        .order_by(Entry.date_created.desc()).all()

    parsed_entries = []

    for e in entries:
        parsed_entries.append({
            "id": e.id,
            "date_created": e.date_created,
            "data": json.loads(e.data)
        })

    return render_template('index.html', entries=parsed_entries)


@app.route('/add', methods=['POST'])
def add():
    if 'user_id' not in session:
        return redirect('/login')

    form_data = {
        "todo": request.form.getlist("todo"),
        "event": request.form['event'],
        "date": request.form['date'],
        "time": request.form['time'],
        "place": request.form['place'],
        "notes": request.form['notes'],
        "remember": request.form.getlist("remember"),
        "gratitude": request.form['gratitude'],
        "diary": request.form['diary']
    }

    new_entry = Entry(
        data=json.dumps(form_data),
        user_id=session['user_id']
    )

    db.session.add(new_entry)
    db.session.commit()

    return redirect('/')

# ======================
# DELETE
# ======================

@app.route('/delete/<int:id>')
def delete(id):
    if 'user_id' not in session:
        return redirect('/login')

    entry = Entry.query.get_or_404(id)

    # security: ensure user owns entry
    if entry.user_id != session['user_id']:
        return "Unauthorized"

    db.session.delete(entry)
    db.session.commit()
    return redirect('/')


# ======================
# CREATE DB
# ======================

@app.route('/create-db')
def create_db():
    db.create_all()
    return "Database Created!"

# ======================
# ENTRY FILE
# ======================
@app.route('/entry/<int:id>')
def entry_detail(id):
    if 'user_id' not in session:
        return redirect('/login')

    entry = Entry.query.get_or_404(id)

    # security: only owner can view
    if entry.user_id != session['user_id']:
        return "Unauthorized"

    data = json.loads(entry.data)

    return render_template('entry.html', entry=entry, data=data)

# ======================
# RUN
# ======================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)