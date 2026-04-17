from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
from datetime import datetime
from werkzeug.utils import secure_filename



app = Flask(__name__)
app.secret_key = "wellcare_secret_key"  # Needed for session and flash messages

app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# --- Database Setup ---
def init_db():
    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    email TEXT NOT NULL,
                    password TEXT NOT NULL
                )''')
    # Create Appointments Table
    c.execute('''CREATE TABLE IF NOT EXISTS appointments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doctor TEXT,
                    date TEXT,
                    time TEXT,
                    notes TEXT,
                    username TEXT
                )''')

    # Create Reports Table
    c.execute('''CREATE TABLE IF NOT EXISTS reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT,
                    description TEXT,
                    uploaded_on TEXT,
                    username TEXT
                )''')
    # Create Medicines Table
    c.execute('''CREATE TABLE IF NOT EXISTS medicines (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    medicine TEXT,
                    time TEXT,
                    notes TEXT
                )''')


    conn.commit()
    conn.close()


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('wellcare.db')
        c = conn.cursor()
        c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)", (name, email, password))
        conn.commit()
        conn.close()

        flash("Registration successful! Please login now 💖")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('wellcare.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['username'] = user[1]  # username is 2nd column
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid email or password ❌")

    return render_template('login.html')


@app.route('/dashboard')
def dashboard():
    username = session.get('username', 'User')
    return render_template('dashboard.html', username=username)


@app.route('/diet', methods=['GET', 'POST'])
def diet():
    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS diet_plan (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT,
                    day TEXT,
                    breakfast TEXT,
                    lunch TEXT,
                    dinner TEXT
                )''')

    # Handle form submission (POST)
    if request.method == 'POST':
        day = request.form.get('day', '')
        breakfast = request.form.get('breakfast', '')
        lunch = request.form.get('lunch', '')
        dinner = request.form.get('dinner', '')
        username = session.get('username', 'Guest')

        c.execute(
            "INSERT INTO diet_plan (username, day, breakfast, lunch, dinner) VALUES (?, ?, ?, ?, ?)",
            (username, day, breakfast, lunch, dinner)
        )
        conn.commit()

    # Always fetch plans for the user (so GET and POST both work)
    username = session.get('username', 'Guest')
    c.execute("SELECT id, day, breakfast, lunch, dinner FROM diet_plan WHERE username=?", (username,))
    plans = c.fetchall()

    conn.close()
    return render_template('diet.html', plans=plans)


@app.route('/delete_diet/<int:id>', methods=['POST'])
def delete_diet(id):
    username = session.get('username', 'Guest')
    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    c.execute("DELETE FROM diet_plan WHERE id=? AND username=?", (id, username))
    conn.commit()
    conn.close()
    return redirect('/diet')

@app.route('/update_diet', methods=['POST'])
def update_diet():
    id = request.form['id']
    day = request.form['day']
    breakfast = request.form['breakfast']
    lunch = request.form['lunch']
    dinner = request.form['dinner']

    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    c.execute("""
        UPDATE diet_plan SET day=?, breakfast=?, lunch=?, dinner=? WHERE id=?
    """, (day, breakfast, lunch, dinner, id))

    conn.commit()
    conn.close()
    return redirect('/diet')


@app.route('/medicine', methods=['GET', 'POST'])
def medicine():
    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    message = None

    if request.method == 'POST':
        try:
            username = session.get('username', 'Guest')
            medicine_name = request.form['medicine']
            time = request.form['time']   # Entered as 12-hour string e.g., 08:30 AM
            notes = request.form.get('notes', '')

            # Insert into database
            c.execute("INSERT INTO medicines (username, medicine, time, notes) VALUES (?, ?, ?, ?)",
                      (username, medicine_name, time, notes))
            conn.commit()
            message = f"{medicine_name} added successfully! 💊"
        except Exception as e:
            message = f"Error: {str(e)}"

    username = session.get('username', 'Guest')
    c.execute("SELECT id, medicine, time, notes FROM medicines WHERE username=?", (username,))
    medicines = c.fetchall()
    conn.close()

    return render_template('medicine.html', medicines=medicines, message=message)

@app.route('/delete_medicine', methods=['POST'])
def delete_medicine():
    medicine_id = request.form.get('medicine_id')
    username = session.get('username', 'Guest')

    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    # Delete only the specific row by ID and username
    c.execute("DELETE FROM medicines WHERE id=? AND username=?", (medicine_id, username))
    conn.commit()
    conn.close()

    flash("Medicine deleted successfully ❌")
    return redirect(url_for('medicine'))

@app.route('/health_records')
def health_records():
    username = session.get('username', 'Guest')
    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()

    # Fetch appointments
    c.execute("SELECT * FROM appointments WHERE username=?", (username,))
    appointments = c.fetchall()

    # Fetch reports
    c.execute("SELECT * FROM reports WHERE username=?", (username,))
    reports = c.fetchall()

    conn.close()
    return render_template('health_records.html', appointments=appointments, reports=reports)

@app.route('/add_appointment', methods=['POST'])
def add_appointment():
    username = session.get('username', 'Guest')
    doctor = request.form['doctor']
    date = request.form['date']
    time = request.form['time']
    notes = request.form['notes']

    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    c.execute("INSERT INTO appointments (doctor, date, time, notes, username) VALUES (?, ?, ?, ?, ?)",
              (doctor, date, time, notes, username))
    conn.commit()
    conn.close()

    flash("Appointment added successfully 💖")
    return redirect(url_for('health_records'))

@app.route('/delete_appointment', methods=['POST'])
def delete_appointment():
    appointment_id = request.form.get('appointment_id')
    username = session.get('username', 'Guest')

    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()
    c.execute("DELETE FROM appointments WHERE id=? AND username=?", (appointment_id, username))
    conn.commit()
    conn.close()

    flash("Appointment deleted successfully 🗑️")
    return redirect(url_for('health_records'))


@app.route('/upload_report', methods=['POST'])
def upload_report():
    username = session.get('username', 'Guest')
    file = request.files['file']
    description = request.form['description']

    if file and file.filename != '':
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        uploaded_on = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect('wellcare.db')
        c = conn.cursor()
        c.execute("INSERT INTO reports (filename, description, uploaded_on, username) VALUES (?, ?, ?, ?)",
                  (filename, description, uploaded_on, username))
        conn.commit()
        conn.close()

        flash("Report uploaded successfully 📄")

    return redirect(url_for('health_records'))


@app.route('/delete_report', methods=['POST'])
def delete_report():
    report_id = request.form.get('report_id')
    filename = request.form.get('filename')
    username = session.get('username', 'Guest')

    conn = sqlite3.connect('wellcare.db')
    c = conn.cursor()

    # Delete from database
    c.execute("DELETE FROM reports WHERE id=? AND username=?", (report_id, username))
    conn.commit()
    conn.close()

    # Delete the actual file if it exists
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(filepath):
        os.remove(filepath)

    flash("Report deleted successfully 🗑️")
    return redirect(url_for('health_records'))


@app.route('/logout')
def logout():
    username = session.get('username', 'User')
    session.pop('username', None)
    return render_template('logout.html', username=username)


init_db()

if __name__ == '__main__':
    app.run(debug=True)
