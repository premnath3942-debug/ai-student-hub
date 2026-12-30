from flask import Flask, render_template, request, jsonify, session, redirect
from google import genai
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "student-hub-secret"

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = db()
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY, user_id INTEGER, question TEXT, answer TEXT)")
    conn.commit()
    conn.close()

create_tables()

@app.route('/')
def home():
    if 'user_id' not in session:
        return redirect('/login')
    return render_template('index.html', name=session['name'])

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        conn = db()
        try:
            conn.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                         (request.form['name'], request.form['email'], request.form['password']))
            conn.commit()
        except:
            return "Indha email already irukku. Login pannunga."
        conn.close()
        return redirect('/login')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        conn = db()
        user = conn.execute("SELECT * FROM users WHERE email=? AND password=?",
                            (request.form['email'], request.form['password'])).fetchone()
        conn.close()
        if user:
            session['user_id'] = user['id']
            session['name'] = user['name']
            return redirect('/')
        return "Email illa password wrong."
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/chat', methods=['POST'])
def chat():
    if 'user_id' not in session:
        return jsonify({'reply': 'First login pannunga.'})

    user_message = request.json['message']

    prompt = f"""
You are the AI Assistant for Srimad Andavan Arts and Science College.
Answer student questions in a friendly and short way.
If you don't know college-specific details, tell them to contact the college office.
Student: {user_message}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt
    )

    conn = db()
    conn.execute("INSERT INTO history (user_id, question, answer) VALUES (?, ?, ?)",
                 (session['user_id'], user_message, response.text))
    conn.commit()
    conn.close()

    return jsonify({'reply': response.text})

@app.route('/history')
def history():
    if 'user_id' not in session:
        return jsonify([])
    conn = db()
    rows = conn.execute("SELECT question, answer FROM history WHERE user_id=? ORDER BY id DESC",
                        (session['user_id'],)).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))