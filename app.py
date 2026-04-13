from flask import Flask, request, render_template, redirect, make_response
import jwt
import datetime
import sqlite3

DB_PATH = 'users.db'   # 👈 keep it simple
app = Flask(__name__)
SECRET_KEY = "mysecretkey"

# ------------------------
# DATABASE SETUP
# ------------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT
        )
    ''')

    conn.commit()
    conn.close()

init_db()

# ------------------------
# HOME PAGE
# ------------------------
@app.route('/')
def home():
    return redirect('/login')

# ------------------------
# LOGIN PAGE (UI)
# ------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = cursor.fetchone()
        conn.close()

        if user:
            token = jwt.encode({
    'user': username,
    'login_time': str(datetime.datetime.utcnow()),  # 👈 ADD THIS LINE
    'exp': datetime.datetime.utcnow() + datetime.timedelta(minutes=30)
}, SECRET_KEY, algorithm="HS256")

            resp = make_response(redirect('/dashboard'))
            resp.set_cookie('token', token if isinstance(token, str) else token.decode('utf-8'))
            return resp

        return "Invalid login"

    return render_template('login.html')

# ------------------------
# REGISTER USER (AUTO ADD FIRST USER)
# ------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('users.db')
        cursor = conn.cursor()

        # check if user already exists
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        if cursor.fetchone():
            conn.close()
            return "User already exists"

        # insert new user
        cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('register.html')

# ------------------------
# DASHBOARD (PROTECTED UI)
# ------------------------
@app.route('/dashboard')
def dashboard():
    token = request.cookies.get('token')

    if not token:
        return redirect('/login')

    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = data['user']
        return render_template('dashboard.html', username=username)
    except:
        return redirect('/login')

@app.route('/profile')
def profile():
    token = request.cookies.get('token')

    if not token:
        return redirect('/login')

    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = data['user']
        return render_template('profile.html', username=username)
    except:
        return redirect('/login')

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    token = request.cookies.get('token')

    if not token:
        return redirect('/login')

    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = data['user']

        if request.method == 'POST':
            new_password = request.form['password']

            conn = sqlite3.connect('users.db')
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET password=? WHERE username=?", (new_password, username))
            conn.commit()
            conn.close()

            return "Password updated successfully"

        return render_template('settings.html')

    except:
        return redirect('/login')

@app.route('/activity')
def activity():
    token = request.cookies.get('token')

    if not token:
        return redirect('/login')

    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        username = data['user']
        login_time = data.get('login_time', 'Not available')

        return render_template('activity.html', username=username, login_time=login_time)
    except:
        return redirect('/login')


# ------------------------
# LOGOUT
# ------------------------
@app.route('/logout')
def logout():
    resp = make_response(redirect('/login'))
    resp.set_cookie('token', '', expires=0)
    return resp

# ------------------------
# RUN SERVER
# ------------------------
import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)