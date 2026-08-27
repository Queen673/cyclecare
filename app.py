"""
CycleCare – Complete Backend (All Syntax Errors Fixed)
"""

import os
import pymysql
import pymysql.cursors
from flask import Flask, request, jsonify, render_template, session, redirect, url_for, send_file
from flask_cors import CORS
from flask_mail import Mail, Message
from dotenv import load_dotenv
from datetime import datetime, timedelta
import secrets
import csv
import io

load_dotenv()

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.getenv('SECRET_KEY', 'dev_secret_key')

# Mail config (optional)
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
mail = Mail(app)
CORS(app)

def get_db_connection():
    return pymysql.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        user=os.getenv('MYSQL_USER', 'root'),
        password=os.getenv('MYSQL_PASSWORD', ''),
        database=os.getenv('MYSQL_DB', 'cyclecare'),
        port=int(os.getenv('MYSQL_PORT', 3306)),
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False
    )

def init_db():
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Users
            cur.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    password VARCHAR(100) NOT NULL,
                    phone VARCHAR(20),
                    gender ENUM('male','female') DEFAULT 'female',
                    partner_email VARCHAR(100),
                    reset_token VARCHAR(100),
                    reset_token_expiry DATETIME,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            try:
                cur.execute("ALTER TABLE users ADD COLUMN partner_email VARCHAR(100)")
            except Exception:
                pass

            # Profiles
            cur.execute('''
                CREATE TABLE IF NOT EXISTS profiles (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    birth_date DATE,
                    avg_cycle_length INT DEFAULT 28,
                    avg_period_duration INT DEFAULT 5,
                    last_period_start DATE,
                    last_period_end DATE,
                    reminder_time TIME,
                    reminder_message VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            # Cycles
            cur.execute('''
                CREATE TABLE IF NOT EXISTS cycles (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    start_date DATE NOT NULL,
                    end_date DATE,
                    cycle_length INT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            # Symptoms
            cur.execute('''
                CREATE TABLE IF NOT EXISTS symptoms (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    mood INT CHECK (mood BETWEEN 1 AND 5),
                    flow ENUM('light','medium','heavy'),
                    cramps INT CHECK (cramps BETWEEN 1 AND 5),
                    headache INT CHECK (headache BETWEEN 1 AND 5),
                    bloating INT CHECK (bloating BETWEEN 1 AND 5),
                    fatigue INT CHECK (fatigue BETWEEN 1 AND 5),
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            # Educational Content
            cur.execute('''
                CREATE TABLE IF NOT EXISTS educational_content (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    title VARCHAR(255) NOT NULL,
                    category ENUM('menstruation','ovulation','fertility','pregnancy','myths','nutrition','mental') NOT NULL,
                    content TEXT NOT NULL,
                    source VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # Reminders
            cur.execute('''
                CREATE TABLE IF NOT EXISTS reminders (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    type ENUM('period','ovulation','fertile','custom') NOT NULL,
                    scheduled_for DATETIME NOT NULL,
                    sent BOOLEAN DEFAULT FALSE,
                    message VARCHAR(255),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            # Conceive tables
            cur.execute('''
                CREATE TABLE IF NOT EXISTS bbt (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    temperature DECIMAL(4,2) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS cervical_mucus (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    type ENUM('dry','sticky','creamy','egg_white') NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS ovulation_tests (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    result ENUM('negative','positive') NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS pregnancy_tests (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    result ENUM('negative','positive') NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS doctor_visits (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            cur.execute('''
                CREATE TABLE IF NOT EXISTS tww_symptoms (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    date DATE NOT NULL,
                    symptom VARCHAR(255) NOT NULL,
                    intensity INT CHECK (intensity BETWEEN 1 AND 5),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            # Messages table
            cur.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    from_user_id INT NOT NULL,
                    to_user_email VARCHAR(100) NOT NULL,
                    subject VARCHAR(255),
                    message TEXT,
                    is_read BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (from_user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            ''')
            conn.commit()

        # Seed demo user and content
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE email = 'demo@cyclecare.com'")
            if not cur.fetchone():
                cur.execute('''
                    INSERT INTO users (name, email, password, phone, gender)
                    VALUES ('Demo User', 'demo@cyclecare.com', 'demo', '+237 6XX XX XX XX', 'female')
                ''')
                user_id = cur.lastrowid
                cur.execute('''
                    INSERT INTO profiles (user_id, avg_cycle_length, avg_period_duration, reminder_time, reminder_message,
                                           last_period_start, last_period_end)
                    VALUES (%s, 28, 5, '09:00:00', 'Time to check your calendar', CURDATE() - INTERVAL 5 DAY, CURDATE() - INTERVAL 1 DAY)
                ''', (user_id,))
                cur.execute('''
                    INSERT INTO cycles (user_id, start_date, end_date, cycle_length)
                    VALUES (%s, CURDATE() - INTERVAL 5 DAY, CURDATE() - INTERVAL 1 DAY, 28)
                ''', (user_id,))
                cur.executemany('''
                    INSERT INTO educational_content (title, category, content, source)
                    VALUES (%s, %s, %s, %s)
                ''', [
                    ('Understanding Your Menstrual Cycle', 'menstruation',
                     'Your menstrual cycle is the monthly series of changes...', 'WHO'),
                    ('How to Calculate Safe Days', 'fertility',
                     'To find your safe days, you need to track your cycle length...', 'Mayo Clinic'),
                    ('Ovulation – When and How to Track', 'ovulation',
                     'Ovulation occurs about 14 days before your next period...', 'NHS'),
                    ('Nutrition and Lifestyle for Hormonal Balance', 'nutrition',
                     'A balanced lifestyle supports healthy hormones...', 'Harvard Health'),
                    ('Emotional Changes During Your Cycle', 'mental',
                     'Hormonal changes can affect your mood...', 'NHS'),
                    ('When to See a Doctor', 'mental',
                     'You should consult a healthcare provider if you experience...', 'WHO'),
                ])
                conn.commit()
        print("✅ MySQL tables ready")
    except Exception as e:
        print("❌ DB init error:", e)
    finally:
        conn.close()

init_db()

def send_email(to, subject, body):
    try:
        if app.config['MAIL_USERNAME'] and app.config['MAIL_PASSWORD']:
            msg = Message(subject, sender=app.config['MAIL_USERNAME'], recipients=[to])
            msg.body = body
            mail.send(msg)
            print(f"📧 Email sent to {to}")
            return True
        else:
            print("⚠️ Email credentials not set. Printing email to console:")
            print(f"To: {to}\nSubject: {subject}\nBody:\n{body}")
            return False
    except Exception as e:
        print(f"❌ Email error: {e}")
        print("📧 Printing email to console:")
        print(f"To: {to}\nSubject: {subject}\nBody:\n{body}")
        return False

def predict_cycle(last_period_start, avg_cycle_length=28):
    if not last_period_start:
        return None
    next_period = last_period_start + timedelta(days=avg_cycle_length)
    ovulation_day = next_period - timedelta(days=14)
    fertile_start = ovulation_day - timedelta(days=5)
    fertile_end = ovulation_day + timedelta(days=1)
    return {
        'next_period': next_period.strftime('%Y-%m-%d'),
        'ovulation_day': ovulation_day.strftime('%Y-%m-%d'),
        'fertile_window_start': fertile_start.strftime('%Y-%m-%d'),
        'fertile_window_end': fertile_end.strftime('%Y-%m-%d'),
        'cycle_day': (datetime.now().date() - last_period_start).days
    }

# ---------- ROUTES ----------
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute('SELECT * FROM users WHERE email = %s AND password = %s', (email, password))
            user = cur.fetchone()
        conn.close()
        if user:
            session['user_id'] = user['id']
            session['gender'] = user.get('gender', 'female')
            return redirect(url_for('dashboard'))
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html', error=None)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cur.fetchone()
        cur.execute('SELECT * FROM profiles WHERE user_id = %s', (session['user_id'],))
        profile = cur.fetchone()
    conn.close()
    return render_template('dashboard.html', user=user, profile=profile)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        gender = request.form.get('gender', 'female')
        last_period_start = request.form.get('last_period_start')
        last_period_end = request.form.get('last_period_end')

        if not name or not email or not password:
            return render_template('register.html', error='All fields are required.')
        if gender == 'female' and not last_period_start:
            return render_template('register.html', error='Please provide your last period start date.')

        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute('SELECT id FROM users WHERE email = %s', (email,))
            if cur.fetchone():
                conn.close()
                return render_template('register.html', error='Email already registered')
            cur.execute('''
                INSERT INTO users (name, email, password, phone, gender)
                VALUES (%s, %s, %s, %s, %s)
            ''', (name, email, password, phone, gender))
            user_id = cur.lastrowid

            if gender == 'female' and last_period_start:
                cur.execute('''
                    INSERT INTO profiles (user_id, last_period_start, last_period_end)
                    VALUES (%s, %s, %s)
                ''', (user_id, last_period_start, last_period_end))
                cur.execute('''
                    INSERT INTO cycles (user_id, start_date, end_date, cycle_length)
                    VALUES (%s, %s, %s, 28)
                ''', (user_id, last_period_start, last_period_end))
            else:
                cur.execute('INSERT INTO profiles (user_id) VALUES (%s)', (user_id,))
            conn.commit()
        conn.close()
        return redirect(url_for('login'))
    return render_template('register.html', error=None)

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute('SELECT id FROM users WHERE email = %s', (email,))
            user = cur.fetchone()
            if user:
                token = secrets.token_urlsafe(32)
                expiry = datetime.now() + timedelta(hours=24)
                cur.execute('''
                    UPDATE users SET reset_token = %s, reset_token_expiry = %s WHERE id = %s
                ''', (token, expiry, user['id']))
                conn.commit()
                reset_link = url_for('reset_password', token=token, _external=True)
                send_email(email, 'Reset Your CycleCare Password', f'Click the link to reset your password: {reset_link}')
                conn.close()
                return render_template('forgot_password.html', message='Password reset link sent to your email.')
            conn.close()
        return render_template('forgot_password.html', error='Email not found.')
    return render_template('forgot_password.html')

@app.route('/reset_password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            SELECT id, email FROM users WHERE reset_token = %s AND reset_token_expiry > NOW()
        ''', (token,))
        user = cur.fetchone()
    conn.close()
    if not user:
        return render_template('reset_password.html', error='Invalid or expired reset link.')

    if request.method == 'POST':
        new_password = request.form.get('password')
        if not new_password or len(new_password) < 4:
            return render_template('reset_password.html', error='Password must be at least 4 characters.')
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute('''
                UPDATE users SET password = %s, reset_token = NULL, reset_token_expiry = NULL WHERE id = %s
            ''', (new_password, user['id']))
            conn.commit()
        conn.close()
        return redirect(url_for('login'))

    return render_template('reset_password.html', token=token)

# ---------- API ----------
@app.route('/api/user', methods=['GET'])
def get_user():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cur.fetchone()
        cur.execute('SELECT * FROM profiles WHERE user_id = %s', (session['user_id'],))
        profile = cur.fetchone()
        partner_data = None
        if user and user.get('partner_email'):
            cur.execute('SELECT id, name FROM users WHERE email = %s', (user['partner_email'],))
            partner_user = cur.fetchone()
            if partner_user:
                cur.execute('SELECT * FROM profiles WHERE user_id = %s', (partner_user['id'],))
                partner_profile = cur.fetchone()
                if partner_profile and partner_profile.get('last_period_start'):
                    partner_pred = predict_cycle(partner_profile['last_period_start'], partner_profile['avg_cycle_length'])
                    partner_data = {
                        'name': partner_user['name'],
                        'profile': partner_profile,
                        'prediction': partner_pred
                    }
    conn.close()
    return jsonify({'user': user, 'profile': profile, 'partner_data': partner_data})

@app.route('/api/profile/update', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    avg_cycle_length = data.get('avg_cycle_length', 28)
    avg_period_duration = data.get('avg_period_duration', 5)
    reminder_time = data.get('reminder_time')
    reminder_message = data.get('reminder_message')
    partner_email = data.get('partner_email')
    gender = data.get('gender')
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            UPDATE profiles SET
                avg_cycle_length = %s,
                avg_period_duration = %s,
                reminder_time = %s,
                reminder_message = %s
            WHERE user_id = %s
        ''', (avg_cycle_length, avg_period_duration, reminder_time, reminder_message, session['user_id']))
        if partner_email is not None:
            cur.execute('UPDATE users SET partner_email = %s WHERE id = %s', (partner_email, session['user_id']))
        if gender:
            cur.execute('UPDATE users SET gender = %s WHERE id = %s', (gender, session['user_id']))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/cycles', methods=['GET'])
def get_cycles():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM cycles WHERE user_id = %s ORDER BY start_date DESC', (session['user_id'],))
        cycles = cur.fetchall()
    conn.close()
    return jsonify({'cycles': cycles})

@app.route('/api/cycles/add', methods=['POST'])
def add_cycle():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    start_date = data.get('start_date')
    end_date = data.get('end_date')
    if not start_date:
        return jsonify({'error': 'Start date required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT start_date FROM cycles WHERE user_id = %s ORDER BY start_date DESC LIMIT 1', (session['user_id'],))
        last = cur.fetchone()
        cycle_length = None
        if last:
            cycle_length = (datetime.strptime(start_date, '%Y-%m-%d') - datetime.strptime(last['start_date'], '%Y-%m-%d')).days
        cur.execute('INSERT INTO cycles (user_id, start_date, end_date, cycle_length) VALUES (%s, %s, %s, %s)',
                    (session['user_id'], start_date, end_date, cycle_length))
        if cycle_length:
            cur.execute('UPDATE profiles SET avg_cycle_length = %s, last_period_start = %s, last_period_end = %s WHERE user_id = %s',
                        (cycle_length, start_date, end_date, session['user_id']))
        else:
            cur.execute('UPDATE profiles SET last_period_start = %s, last_period_end = %s WHERE user_id = %s',
                        (start_date, end_date, session['user_id']))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/cycles_with_symptoms', methods=['GET'])
def get_cycles_with_symptoms():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            SELECT 
                c.id, c.start_date, c.end_date, c.cycle_length,
                s.date AS symptom_date, s.mood, s.flow, s.cramps, 
                s.headache, s.bloating, s.fatigue, s.notes
            FROM cycles c
            LEFT JOIN symptoms s ON c.user_id = s.user_id 
                AND s.date BETWEEN c.start_date AND IFNULL(c.end_date, DATE_ADD(c.start_date, INTERVAL 7 DAY))
            WHERE c.user_id = %s
            ORDER BY c.start_date DESC
        ''', (session['user_id'],))
        rows = cur.fetchall()
    conn.close()
    cycles = {}
    for row in rows:
        cid = row['id']
        if cid not in cycles:
            cycles[cid] = {
                'id': cid,
                'start_date': row['start_date'],
                'end_date': row['end_date'],
                'cycle_length': row['cycle_length'],
                'symptoms': []
            }
        if row['symptom_date']:
            cycles[cid]['symptoms'].append({
                'date': row['symptom_date'],
                'mood': row['mood'],
                'flow': row['flow'],
                'cramps': row['cramps'],
                'headache': row['headache'],
                'bloating': row['bloating'],
                'fatigue': row['fatigue'],
                'notes': row['notes']
            })
    return jsonify({'cycles': list(cycles.values())})

@app.route('/api/symptoms', methods=['GET'])
def get_symptoms():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM symptoms WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        symptoms = cur.fetchall()
    conn.close()
    return jsonify({'symptoms': symptoms})

@app.route('/api/symptoms/add', methods=['POST'])
def add_symptoms():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    mood = data.get('mood')
    flow = data.get('flow')
    cramps = data.get('cramps')
    headache = data.get('headache')
    bloating = data.get('bloating')
    fatigue = data.get('fatigue')
    notes = data.get('notes')
    if not date:
        return jsonify({'error': 'Date required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            INSERT INTO symptoms (user_id, date, mood, flow, cramps, headache, bloating, fatigue, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''', (session['user_id'], date, mood, flow, cramps, headache, bloating, fatigue, notes))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/prediction', methods=['GET'])
def get_prediction():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT last_period_start, avg_cycle_length FROM profiles WHERE user_id = %s', (session['user_id'],))
        profile = cur.fetchone()
    conn.close()
    if not profile or not profile['last_period_start']:
        return jsonify({'error': 'No period data'}), 400
    prediction = predict_cycle(profile['last_period_start'], profile['avg_cycle_length'])
    return jsonify(prediction)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            SELECT COALESCE(AVG(cycle_length), 0) as avg_cycle_length,
                   COALESCE(AVG(DATEDIFF(end_date, start_date) + 1), 0) as avg_period_duration
            FROM cycles
            WHERE user_id = %s AND cycle_length IS NOT NULL AND end_date IS NOT NULL
        ''', (session['user_id'],))
        stats = cur.fetchone()
        cur.execute('SELECT last_period_start, avg_cycle_length FROM profiles WHERE user_id = %s', (session['user_id'],))
        profile = cur.fetchone()
    conn.close()
    avg_cycle = stats['avg_cycle_length'] if stats['avg_cycle_length'] else 0
    avg_period = stats['avg_period_duration'] if stats['avg_period_duration'] else 0
    return jsonify({
        'avg_cycle_length': round(avg_cycle, 1),
        'avg_period_duration': round(avg_period, 1),
        'last_period_start': profile['last_period_start'].strftime('%Y-%m-%d') if profile and profile['last_period_start'] else None,
        'avg_cycle_length_profile': profile['avg_cycle_length'] if profile else 28
    })

@app.route('/api/educational', methods=['GET'])
def get_educational():
    category = request.args.get('category', 'all')
    conn = get_db_connection()
    with conn.cursor() as cur:
        if category == 'all':
            cur.execute('SELECT * FROM educational_content ORDER BY created_at DESC')
        else:
            cur.execute('SELECT * FROM educational_content WHERE category = %s ORDER BY created_at DESC', (category,))
        articles = cur.fetchall()
    conn.close()
    return jsonify({'articles': articles})

@app.route('/api/actions', methods=['GET'])
def get_actions():
    actions = {
        'foods': [
            {'name': 'Dark chocolate (magnesium)', 'icon': 'fa-utensils', 'color': '#98FF98'},
            {'name': 'Bananas (potassium)', 'icon': 'fa-utensils', 'color': '#98FF98'},
            {'name': 'Ginger tea (anti‑inflammatory)', 'icon': 'fa-utensils', 'color': '#98FF98'},
            {'name': 'Leafy greens (iron)', 'icon': 'fa-utensils', 'color': '#98FF98'},
            {'name': 'Salmon (omega‑3)', 'icon': 'fa-utensils', 'color': '#98FF98'}
        ],
        'exercises': [
            {'name': 'Gentle walking', 'icon': 'fa-walking', 'color': '#88D0FF'},
            {'name': 'Yoga (cat‑cow, child’s pose)', 'icon': 'fa-yoga', 'color': '#88D0FF'},
            {'name': 'Light stretching', 'icon': 'fa-running', 'color': '#88D0FF'},
            {'name': 'Pelvic tilts', 'icon': 'fa-child', 'color': '#88D0FF'},
            {'name': 'Swimming (if you have access)', 'icon': 'fa-swimmer', 'color': '#88D0FF'}
        ],
        'remedies': [
            {'name': 'Heat pad or hot water bottle', 'icon': 'fa-hot-tub', 'color': '#FF8A80'},
            {'name': 'Warm bath with Epsom salts', 'icon': 'fa-bath', 'color': '#FF8A80'},
            {'name': 'Massage with essential oils', 'icon': 'fa-hand-sparkles', 'color': '#FF8A80'},
            {'name': 'Hydration (drink plenty of water)', 'icon': 'fa-tint', 'color': '#FF8A80'},
            {'name': 'Over‑the‑counter pain relief', 'icon': 'fa-pills', 'color': '#FF8A80'}
        ]
    }
    return jsonify(actions)

@app.route('/api/learn', methods=['GET'])
def get_learn_content():
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM educational_content ORDER BY created_at DESC')
        articles = cur.fetchall()
    conn.close()
    sections = []
    for art in articles:
        sections.append({
            'title': art['title'],
            'content': art['content']
        })
    if not sections:
        sections = [
            {'title': '🩸 Understanding Your Menstrual Cycle', 'content': 'Your menstrual cycle is the monthly series of changes...'},
            {'title': '📅 How to Calculate Safe Days', 'content': 'To find your safe days, track your cycle length...'},
            {'title': '🥚 Ovulation – When and How to Track', 'content': 'Ovulation occurs about 14 days before your next period...'},
            {'title': '🥗 Nutrition and Lifestyle for Hormonal Balance', 'content': 'A balanced lifestyle supports healthy hormones...'},
            {'title': '❤️ Emotional Changes During Your Cycle', 'content': 'Hormonal changes can affect your mood...'},
            {'title': '🏥 When to See a Doctor', 'content': 'You should consult a healthcare provider if you experience...'}
        ]
    return jsonify({'sections': sections})

# ---------- MESSAGES ----------
@app.route('/api/messages', methods=['GET'])
def get_messages():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT email FROM users WHERE id = %s', (session['user_id'],))
        user = cur.fetchone()
        email = user['email']
        cur.execute('''
            SELECT m.*, u.name as from_name 
            FROM messages m
            LEFT JOIN users u ON m.from_user_id = u.id
            WHERE m.to_user_email = %s OR m.from_user_id = %s
            ORDER BY m.created_at DESC
        ''', (email, session['user_id']))
        messages = cur.fetchall()
    conn.close()
    for msg in messages:
        msg['is_read'] = bool(msg['is_read'])
    return jsonify({'messages': messages})

@app.route('/api/messages/send', methods=['POST'])
def send_message():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    to_email = data.get('to_email')
    subject = data.get('subject', 'Cycle Update')
    message = data.get('message', '')
    if not to_email:
        return jsonify({'error': 'Recipient email required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT id FROM users WHERE email = %s', (to_email,))
        if not cur.fetchone():
            conn.close()
            return jsonify({'error': 'Recipient not found'}), 404
        cur.execute('''
            INSERT INTO messages (from_user_id, to_user_email, subject, message)
            VALUES (%s, %s, %s, %s)
        ''', (session['user_id'], to_email, subject, message))
        conn.commit()
    conn.close()
    send_email(to_email, f'CycleCare – {subject}', message)
    return jsonify({'success': True})

@app.route('/api/messages/<int:msg_id>/read', methods=['POST'])
def mark_message_read(msg_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('UPDATE messages SET is_read = TRUE WHERE id = %s', (msg_id,))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/messages/<int:msg_id>/delete', methods=['POST'])
def delete_message(msg_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            SELECT to_user_email, from_user_id FROM messages WHERE id = %s
        ''', (msg_id,))
        msg = cur.fetchone()
        if not msg:
            conn.close()
            return jsonify({'error': 'Message not found'}), 404
        cur.execute('SELECT email FROM users WHERE id = %s', (session['user_id'],))
        user = cur.fetchone()
        email = user['email']
        if msg['to_user_email'] != email and msg['from_user_id'] != session['user_id']:
            conn.close()
            return jsonify({'error': 'Not authorized to delete this message'}), 403
        cur.execute('DELETE FROM messages WHERE id = %s', (msg_id,))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

# ---------- CONCEIVE ENDPOINTS ----------
@app.route('/api/bbt', methods=['GET'])
def get_bbt():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM bbt WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        data = cur.fetchall()
    conn.close()
    return jsonify({'bbt': data})

@app.route('/api/bbt/add', methods=['POST'])
def add_bbt():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    temperature = data.get('temperature')
    if not date or temperature is None:
        return jsonify({'error': 'Date and temperature required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO bbt (user_id, date, temperature) VALUES (%s, %s, %s)',
                    (session['user_id'], date, temperature))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/cervical_mucus', methods=['GET'])
def get_cervical_mucus():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM cervical_mucus WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        data = cur.fetchall()
    conn.close()
    return jsonify({'cervical_mucus': data})

@app.route('/api/cervical_mucus/add', methods=['POST'])
def add_cervical_mucus():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    type_ = data.get('type')
    if not date or not type_:
        return jsonify({'error': 'Date and type required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO cervical_mucus (user_id, date, type) VALUES (%s, %s, %s)',
                    (session['user_id'], date, type_))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/ovulation_tests', methods=['GET'])
def get_ovulation_tests():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM ovulation_tests WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        data = cur.fetchall()
    conn.close()
    return jsonify({'ovulation_tests': data})

@app.route('/api/ovulation_tests/add', methods=['POST'])
def add_ovulation_test():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    result = data.get('result')
    if not date or not result:
        return jsonify({'error': 'Date and result required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO ovulation_tests (user_id, date, result) VALUES (%s, %s, %s)',
                    (session['user_id'], date, result))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/pregnancy_tests', methods=['GET'])
def get_pregnancy_tests():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM pregnancy_tests WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        data = cur.fetchall()
    conn.close()
    return jsonify({'pregnancy_tests': data})

@app.route('/api/pregnancy_tests/add', methods=['POST'])
def add_pregnancy_test():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    result = data.get('result')
    if not date or not result:
        return jsonify({'error': 'Date and result required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO pregnancy_tests (user_id, date, result) VALUES (%s, %s, %s)',
                    (session['user_id'], date, result))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

# --- FIXED: methods=['GET'] (not methods(['GET'])) ---
@app.route('/api/doctor_visits', methods=['GET'])
def get_doctor_visits():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM doctor_visits WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        data = cur.fetchall()
    conn.close()
    return jsonify({'doctor_visits': data})

@app.route('/api/doctor_visits/add', methods=['POST'])
def add_doctor_visit():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    notes = data.get('notes', '')
    if not date:
        return jsonify({'error': 'Date required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO doctor_visits (user_id, date, notes) VALUES (%s, %s, %s)',
                    (session['user_id'], date, notes))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/tww_symptoms', methods=['GET'])
def get_tww_symptoms():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM tww_symptoms WHERE user_id = %s ORDER BY date DESC', (session['user_id'],))
        data = cur.fetchall()
    conn.close()
    return jsonify({'tww_symptoms': data})

@app.route('/api/tww_symptoms/add', methods=['POST'])
def add_tww_symptom():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    date = data.get('date')
    symptom = data.get('symptom')
    intensity = data.get('intensity')
    if not date or not symptom:
        return jsonify({'error': 'Date and symptom required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('INSERT INTO tww_symptoms (user_id, date, symptom, intensity) VALUES (%s, %s, %s, %s)',
                    (session['user_id'], date, symptom, intensity))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/export_data', methods=['GET'])
def export_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT * FROM cycles WHERE user_id = %s', (session['user_id'],))
        cycles = cur.fetchall()
        cur.execute('SELECT * FROM symptoms WHERE user_id = %s', (session['user_id'],))
        symptoms = cur.fetchall()
        cur.execute('SELECT * FROM bbt WHERE user_id = %s', (session['user_id'],))
        bbt = cur.fetchall()
        cur.execute('SELECT * FROM cervical_mucus WHERE user_id = %s', (session['user_id'],))
        mucus = cur.fetchall()
        cur.execute('SELECT * FROM ovulation_tests WHERE user_id = %s', (session['user_id'],))
        ov_tests = cur.fetchall()
        cur.execute('SELECT * FROM pregnancy_tests WHERE user_id = %s', (session['user_id'],))
        preg_tests = cur.fetchall()
        cur.execute('SELECT * FROM doctor_visits WHERE user_id = %s', (session['user_id'],))
        visits = cur.fetchall()
        cur.execute('SELECT * FROM tww_symptoms WHERE user_id = %s', (session['user_id'],))
        tww = cur.fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Data Type', 'Date', 'Details'])
    for c in cycles:
        writer.writerow(['Cycle', c['start_date'], f"End: {c['end_date']}, Length: {c['cycle_length']}"])
    for s in symptoms:
        writer.writerow(['Symptom', s['date'], f"Mood:{s['mood']}, Flow:{s['flow']}, Cramps:{s['cramps']}"])
    for b in bbt:
        writer.writerow(['BBT', b['date'], f"Temp: {b['temperature']}"])
    for m in mucus:
        writer.writerow(['Cervical Mucus', m['date'], f"Type: {m['type']}"])
    for o in ov_tests:
        writer.writerow(['Ovulation Test', o['date'], f"Result: {o['result']}"])
    for p in preg_tests:
        writer.writerow(['Pregnancy Test', p['date'], f"Result: {p['result']}"])
    for v in visits:
        writer.writerow(['Doctor Visit', v['date'], f"Notes: {v['notes']}"])
    for t in tww:
        writer.writerow(['TWW Symptom', t['date'], f"{t['symptom']} (intensity {t['intensity']})"])

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name='cyclecare_data.csv'
    )

# ---------- SHARE WITH PARTNER (using messages) ----------
@app.route('/api/share_with_partner', methods=['POST'])
def share_with_partner():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    partner_email = data.get('partner_email')
    message = data.get('message', '')
    if not partner_email:
        return jsonify({'error': 'Partner email required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('SELECT name, email FROM users WHERE id = %s', (session['user_id'],))
        current_user = cur.fetchone()
        cur.execute('SELECT id, email FROM users WHERE email = %s', (partner_email,))
        partner = cur.fetchone()
        if not partner:
            conn.close()
            return jsonify({'error': 'Partner not found'}), 404
        cur.execute('SELECT * FROM profiles WHERE user_id = %s', (session['user_id'],))
        profile = cur.fetchone()
        if not profile or not profile['last_period_start']:
            conn.close()
            return jsonify({'error': 'No cycle data to share'}), 400
        pred = predict_cycle(profile['last_period_start'], profile['avg_cycle_length'])
        body = f"""Your partner ({current_user['name']}) has shared their cycle information:

Next Period: {pred['next_period']}
Ovulation Day: {pred['ovulation_day']}
Fertile Window: {pred['fertile_window_start']} to {pred['fertile_window_end']}
Current Cycle Day: {pred['cycle_day']}

Message: {message}"""
        subject = f"Cycle Update from {current_user['name']}"
        cur.execute('''
            INSERT INTO messages (from_user_id, to_user_email, subject, message)
            VALUES (%s, %s, %s, %s)
        ''', (session['user_id'], partner_email, subject, body))
        conn.commit()
    conn.close()
    send_email(partner_email, f'CycleCare – {subject}', body)
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True, port=5000)