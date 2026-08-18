"""
CycleCare – Menstrual Health Tracker
Flask + MySQL + Twilio
Full backend with navbar pages, calendar, auto-prompt, educational content, actions with icons
"""

import os
import pymysql
import pymysql.cursors
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from flask_cors import CORS
from dotenv import load_dotenv
from datetime import datetime, timedelta
import random

load_dotenv()

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.getenv('SECRET_KEY', 'dev_secret_key')
CORS(app)

# ---------- DATABASE CONNECTION ----------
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

# ---------- INITIALIZE DATABASE ----------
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
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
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
            conn.commit()

        # Seed demo user and educational content
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM users WHERE email = 'demo@cyclecare.com'")
            if not cur.fetchone():
                cur.execute('''
                    INSERT INTO users (name, email, password, phone)
                    VALUES ('Demo User', 'demo@cyclecare.com', 'demo', '+237 6XX XX XX XX')
                ''')
                user_id = cur.lastrowid
                cur.execute('''
                    INSERT INTO profiles (user_id, avg_cycle_length, avg_period_duration, reminder_time, reminder_message)
                    VALUES (%s, 28, 5, '09:00:00', 'Time to check your calendar')
                ''', (user_id,))
                cur.executemany('''
                    INSERT INTO educational_content (title, category, content, source)
                    VALUES (%s, %s, %s, %s)
                ''', [
                    ('Understanding Your Menstrual Cycle', 'menstruation',
                     'The menstrual cycle is the monthly series of changes a woman\'s body goes through in preparation for pregnancy. The average cycle is 28 days, but it can range from 21 to 35 days. The cycle is divided into four phases: menstruation, follicular, ovulation, and luteal.',
                     'World Health Organization'),
                    ('How to Calculate Safe Days', 'fertility',
                     'To find your safe days, you need to track your cycle length for at least 6 months. Subtract 18 from the shortest cycle to get the first fertile day, and subtract 11 from the longest cycle to get the last fertile day. Avoid unprotected sex during that window if you\'re not planning to conceive.',
                     'Mayo Clinic'),
                    ('Ovulation – When and How to Track', 'ovulation',
                     'Ovulation occurs about 14 days before your next period. You can track it using a calendar, observing cervical mucus, or using ovulation predictor kits. If your cycle is regular, you can predict ovulation by subtracting 14 from your cycle length.',
                     'NHS'),
                    ('Nutrition and Lifestyle for Hormonal Balance', 'nutrition',
                     'Eating a balanced diet rich in fruits, vegetables, whole grains, and healthy fats can support hormonal health. Avoid excessive caffeine and sugar, which can worsen PMS symptoms. Regular exercise, adequate sleep, and stress management are also crucial.',
                     'Harvard Health'),
                ])
                conn.commit()
        print("✅ MySQL tables and demo data ready")
    except Exception as e:
        print("❌ DB init error:", e)
    finally:
        conn.close()

init_db()

# ---------- SMS (Twilio) ----------
def send_sms(phone, message):
    account_sid = os.getenv('TWILIO_ACCOUNT_SID')
    auth_token = os.getenv('TWILIO_AUTH_TOKEN')
    twilio_number = os.getenv('TWILIO_PHONE_NUMBER')
    if account_sid and auth_token and twilio_number:
        try:
            from twilio.rest import Client
            client = Client(account_sid, auth_token)
            client.messages.create(body=message, from_=twilio_number, to=phone)
            print(f"📲 SMS sent to {phone}: {message}")
            return True
        except Exception as e:
            print(f"Twilio error: {e}")
    print(f"📲 SMS to {phone}: {message}")
    return False

# ---------- CYCLE PREDICTION ----------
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
            return redirect(url_for('dashboard'))
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html', error=None)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        conn = get_db_connection()
        with conn.cursor() as cur:
            cur.execute('SELECT id FROM users WHERE email = %s', (email,))
            if cur.fetchone():
                conn.close()
                return render_template('register.html', error='Email already registered')
            cur.execute('INSERT INTO users (name, email, password, phone) VALUES (%s, %s, %s, %s)',
                        (name, email, password, phone))
            user_id = cur.lastrowid
            cur.execute('INSERT INTO profiles (user_id) VALUES (%s)', (user_id,))
            conn.commit()
        conn.close()
        return redirect(url_for('login'))
    return render_template('register.html', error=None)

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
    conn.close()
    return jsonify({'user': user, 'profile': profile})

@app.route('/api/profile/update', methods=['POST'])
def update_profile():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    avg_cycle_length = data.get('avg_cycle_length', 28)
    avg_period_duration = data.get('avg_period_duration', 5)
    reminder_time = data.get('reminder_time')
    reminder_message = data.get('reminder_message')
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

@app.route('/api/reminders/schedule', methods=['POST'])
def schedule_reminder():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    data = request.get_json()
    type_ = data.get('type')
    scheduled_for = data.get('scheduled_for')
    message = data.get('message')
    if not type_ or not scheduled_for:
        return jsonify({'error': 'Type and time required'}), 400
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            INSERT INTO reminders (user_id, type, scheduled_for, message)
            VALUES (%s, %s, %s, %s)
        ''', (session['user_id'], type_, scheduled_for, message))
        conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/reminders/send', methods=['POST'])
def send_reminders():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    conn = get_db_connection()
    with conn.cursor() as cur:
        cur.execute('''
            SELECT r.*, u.phone FROM reminders r
            JOIN users u ON r.user_id = u.id
            WHERE r.sent = FALSE AND r.user_id = %s AND r.scheduled_for <= NOW()
            ORDER BY r.scheduled_for ASC LIMIT 1
        ''', (session['user_id'],))
        reminder = cur.fetchone()
        if reminder:
            send_sms(reminder['phone'], reminder['message'] or 'Reminder from CycleCare')
            cur.execute('UPDATE reminders SET sent = TRUE WHERE id = %s', (reminder['id'],))
            conn.commit()
    conn.close()
    return jsonify({'success': True})

# ---------- NEW ENDPOINTS FOR NAVBAR PAGES ----------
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
    content = {
        'sections': [
            {
                'title': '🩸 Understanding Your Menstrual Cycle',
                'content': 'Your menstrual cycle is the monthly series of changes a woman\'s body goes through in preparation for pregnancy. The average cycle is 28 days, but it can range from 21 to 35 days. The cycle is divided into four phases:\n\n• Menstruation (Days 1-5): Your period – the lining of your uterus comes out as blood.\n• Follicular Phase (Days 6-13): Your body prepares an egg to be released. You might feel more energetic.\n• Ovulation (Day 14): Your ovary releases an egg. This is when you can get pregnant.\n• Luteal Phase (Days 15-28): Your body prepares for pregnancy. If no pregnancy happens, you get your period.'
            },
            {
                'title': '📅 How to Calculate Safe Days (Family Planning)',
                'content': 'To find your safe days, you need to track your cycle length for at least 6 months.\n\n1. Find your shortest cycle length and subtract 18. This gives you the first fertile day.\n2. Find your longest cycle length and subtract 11. This gives you the last fertile day.\n3. Your fertile window is between these two dates.\n\nExample: If your shortest cycle is 26 days and longest is 30 days:\n• First fertile day: 26 - 18 = Day 8\n• Last fertile day: 30 - 11 = Day 19\n• Your fertile window is Days 8-19 of your cycle.\n\nAvoid unprotected sex during this window if you\'re not planning to conceive.'
            },
            {
                'title': '🥚 Ovulation – When and How to Track',
                'content': 'Ovulation is the release of a mature egg from the ovary. It usually occurs around Day 14 of a 28-day cycle. You can track ovulation using these methods:\n\n1. Calendar Method: Ovulation = Next Period - 14 days\n2. Cervical Mucus: Around ovulation, mucus becomes clear, slippery, and stretchy (like egg whites).\n3. Ovulation Predictor Kits (OPKs): These detect the LH surge that happens 24-36 hours before ovulation.\n4. Basal Body Temperature (BBT): A slight temperature rise (0.2°C) occurs after ovulation.\n\nTracking ovulation helps with both planning pregnancy and avoiding it.'
            },
            {
                'title': '🥗 Nutrition and Lifestyle for Hormonal Balance',
                'content': 'A balanced lifestyle supports healthy hormones:\n\n• Eat a diet rich in fruits, vegetables, whole grains, and healthy fats (avocado, nuts, olive oil).\n• Avoid excessive caffeine and sugar – they can worsen PMS symptoms.\n• Exercise regularly – even 30 minutes of walking daily helps.\n• Prioritize sleep – aim for 7-9 hours per night.\n• Manage stress – try meditation, journaling, or talking to a friend.\n• Stay hydrated – drink at least 8 glasses of water per day.\n• Consider supplements like magnesium, zinc, and vitamin B6 (consult a doctor first).'
            },
            {
                'title': '❤️ Emotional Changes During Your Cycle',
                'content': 'Hormonal changes can affect your mood throughout your cycle:\n\n• Menstrual Phase (Days 1-5): Lower energy, need for rest, more emotional sensitivity.\n• Follicular Phase (Days 6-13): Higher energy, optimism, creativity.\n• Ovulation (Day 14): Peak confidence, social energy, feeling attractive.\n• Luteal Phase (Days 15-28): PMS symptoms – irritability, anxiety, food cravings, fatigue.\n\nUnderstanding these patterns can help you plan your activities and practice self-care during each phase.'
            },
            {
                'title': '🏥 When to See a Doctor',
                'content': 'You should consult a healthcare provider if you experience:\n\n• Periods that are very heavy (soaking a pad every 1-2 hours)\n• Periods that last more than 7 days\n• Severe pain that interferes with daily activities\n• Irregular cycles (cycles shorter than 21 days or longer than 35 days)\n• No period for 3 months (and you\'re not pregnant)\n• Bleeding between periods\n• PMS symptoms that are severe and affect your daily life\n\nEarly detection and treatment of these issues can improve your quality of life.'
            }
        ]
    }
    return jsonify(content)

if __name__ == '__main__':
    app.run(debug=True, port=5000)