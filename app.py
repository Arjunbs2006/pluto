from flask import Flask, render_template, request, redirect, send_from_directory, url_for
import os
import sqlite3
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
DB_FILE = 'data.db'

# --------------------- Database Setup ---------------------
def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uploader_name TEXT,
            description TEXT,
            file_name TEXT,
            file_path TEXT,
            upload_time TEXT
        )''')
init_db()

# --------------------- Routes ---------------------
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    name = request.form.get('name')
    desc = request.form.get('description')
    file = request.files.get('file')

    if not file or not name:
        return "Missing file or name", 400

    filename = secure_filename(file.filename)
    if filename == '':
        return "No selected file", 400

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    with sqlite3.connect(DB_FILE) as conn:
        conn.execute(
            "INSERT INTO files (uploader_name, description, file_name, file_path, upload_time) VALUES (?, ?, ?, ?, ?)",
            (name, desc, filename, filepath, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
    return "File uploaded successfully!", 200

@app.route('/list')
def list_files():
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, uploader_name, description, file_name, upload_time FROM files ORDER BY id DESC")
        files = cur.fetchall()
    return render_template('list.html', files=files)

@app.route('/uploads/<path:filename>')
def serve_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# --------------------- Delete File ---------------------
@app.route('/delete/<int:file_id>', methods=['POST'])
def delete_file(file_id):
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute("SELECT file_path FROM files WHERE id = ?", (file_id,))
        row = cur.fetchone()
        if row:
            file_path = row[0]
            # delete from filesystem
            if os.path.exists(file_path):
                os.remove(file_path)
            # delete from DB
            cur.execute("DELETE FROM files WHERE id = ?", (file_id,))
            conn.commit()
    return redirect(url_for('list_files'))

# --------------------- Run Server ---------------------
if __name__ == '__main__':
    app.run(debug=True)
