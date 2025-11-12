from flask import Flask, request, jsonify, session
import sqlite3
from num2words import num2words
import os
DB_PATH = os.getenv("DB_PATH", "phones.db")

app = Flask(__name__)
app.secret_key = 'jttelecom_secret_key'  # change this for production

# ---------- DATABASE SETUP ----------
def init_db():
    conn = sqlite3.connect(DB_PATH)

    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS phones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand TEXT,
            model TEXT UNIQUE,
            price INTEGER
        )
    ''')

    # sample data with expanded brands
    sample_data = [
        ('Samsung', 'Samsung A15', 3200),
        ('Samsung', 'Samsung M14', 6500),
        ('iPhone', 'iPhone 13', 9500),
        ('Redmi', 'Redmi Note 12', 2850),
        ('Redmi', 'Redmi 12C', 10500),
        ('Vivo', 'Vivo Y20', 3000),
        ('Realme', 'Realme Narzo 60', 3400),
        ('Oppo', 'Oppo A58', 3100),
        ('OnePlus', 'OnePlus Nord CE 3', 4200),
        ('Nothing', 'Nothing Phone 1', 28000),
        ('POCO', 'POCO X5', 13000),
        ('Nokia', 'Nokia G21', 9000),
        ('Tecno', 'Tecno Spark 9', 8000),
        ('Infinix', 'Infinix Hot 12', 7500),
        ('Motorola', 'Moto G22', 11000),
        ('Lava', 'Lava Blaze', 7000)
    ]

    for brand, model, price in sample_data:
        c.execute('INSERT OR IGNORE INTO phones (brand, model, price) VALUES (?, ?, ?)', (brand, model, price))
    conn.commit()
    conn.close()

# ---------- ROUTES ----------
@app.route('/')
def home():
    with open('index.html', 'r', encoding='utf-8') as f:
        return f.read()

@app.route('/get_models', methods=['POST'])
def get_models():
    brand = request.json.get('brand', '').strip().lower()
    conn = sqlite3.connect(DB_PATH)

    c = conn.cursor()
    c.execute("SELECT model FROM phones WHERE LOWER(brand)=? ORDER BY model", (brand,))
    models = [row[0] for row in c.fetchall()]
    conn.close()
    return jsonify({"models": models})

@app.route('/get_price', methods=['POST'])
def get_price():
    model_name = request.json.get('model', '').strip().lower()
    model_name = model_name.replace('.', '').replace(',', '')

    conn = sqlite3.connect(DB_PATH)

    c = conn.cursor()
    c.execute("SELECT model, price FROM phones WHERE LOWER(model)=?", (model_name,))
    row = c.fetchone()
    conn.close()

    if row:
        model, price = row
        spoken_price = num2words(price, lang='en_IN')
        return jsonify({
            "model": model,
            "price": price,
            "spoken_price": spoken_price
        })
    else:
        return jsonify({"error": "Model not found"})

# ---------- ADMIN AUTH ----------
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "jtadmin123")
 # change this password for your use

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    password = data.get('password', '')
    if password == ADMIN_PASSWORD:
        session['admin'] = True
        return jsonify({"message": "Login successful"})
    return jsonify({"error": "Invalid password"}), 401

@app.route('/logout', methods=['POST'])
def logout():
    session.pop('admin', None)
    return jsonify({"message": "Logged out"})

@app.route('/is_admin', methods=['GET'])
def is_admin():
    return jsonify({"is_admin": session.get('admin', False)})

# ---------- ADMIN ONLY ADD/UPDATE ----------
@app.route('/add_model', methods=['POST'])
def add_model():
    if not session.get('admin'):
        return jsonify({"error": "Unauthorized"}), 403

    data = request.json
    brand = data.get('brand', '').strip()
    model = data.get('model', '').strip()
    price = data.get('price')

    if not brand or not model or not price:
        return jsonify({"error": "Missing data"})

    conn = sqlite3.connect(DB_PATH)

    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO phones (brand, model, price) VALUES (?, ?, ?)', (brand, model, price))
    conn.commit()
    conn.close()
    return jsonify({"message": f"{model} added/updated successfully"})


# ---------- RUN ----------
if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=10000)
