import sqlite3
from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory
import os
import base64
import re

app = Flask(__name__, template_folder='templates')

# Serve specific static HTML files from templates directory
@app.route('/addstudent.html')
def add_student_html():
    return render_template('addstudent.html')

@app.route('/index.html')
def index_html():
    return render_template('index.html')

@app.route('/getstudent.html')
def get_student_html():
    return render_template('getstudent.html')

@app.route('/checkattendance.html')
def check_attendance_html():
    return render_template('checkattendance.html')

# Serve uploaded images
@app.route('/images/<filename>')
def uploaded_file(filename):
    try:
        return send_from_directory('images', filename)
    except FileNotFoundError:
        return 'File not found', 404

# Serve QR code library
@app.route('/qrcode.min.js')
def qrcode_js():
    return send_from_directory('static', 'qrcode.min.js')

# Serve Bootstrap CSS
@app.route('/bootstrap.min.css')
def bootstrap_css():
    return send_from_directory('static', 'bootstrap.min.css')

# Serve Bootstrap JS
@app.route('/bootstrap.bundle.min.js')
def bootstrap_js():
    return send_from_directory('static', 'bootstrap.bundle.min.js')

# Database setup
DATABASE = 'db/school.db'

# Create images directory if it doesn't exist
if not os.path.exists('images'):
    os.makedirs('images')

def init_db():
    """Initialize the database with the students table"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Create students table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            idno VARCHAR(15) UNIQUE,
            lastname VARCHAR(50),
            firstname VARCHAR(50),
            course VARCHAR(15),
            level VARCHAR(5),
            image VARCHAR(25)
        )
    ''')
    
    conn.commit()
    conn.close()

# Initialize database when app starts
init_db()

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/addstudent')
def add_student_page():
    return render_template('addstudent.html')

@app.route('/api/students', methods=['GET'])
def get_students():
    """Get all students"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, idno, lastname, firstname, course, level, image FROM students')
    students = cursor.fetchall()
    
    # Convert to list of dictionaries
    student_list = []
    for student in students:
        student_list.append({
            'id': student[0],
            'idno': student[1],
            'lastname': student[2],
            'firstname': student[3],
            'course': student[4],
            'level': student[5],
            'image': student[6]
        })
    
    conn.close()
    return jsonify(student_list)

@app.route('/api/students', methods=['POST'])
def add_student():
    """Add a new student"""
    data = request.get_json()
    
    # Extract image data if present
    image_data = data.get('imageData', None)
    image_filename = data.get('image', None)
    
    # Save image file if data is provided
    if image_data and image_filename:
        try:
            # Remove data URL prefix if present
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]
            
            # Decode and save image
            image_binary = base64.b64decode(image_data)
            with open(os.path.join('images', image_filename), 'wb') as f:
                f.write(image_binary)
        except Exception as e:
            return jsonify({'success': False, 'error': 'Failed to save image: ' + str(e)}), 500
    
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO students (idno, lastname, firstname, course, level, image)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data['idno'],
            data['lastname'],
            data['firstname'],
            data['course'],
            data['level'],
            image_filename or 'default.jpg'
        ))
        
        conn.commit()
        student_id = cursor.lastrowid
        conn.close()
        
        return jsonify({'success': True, 'id': student_id}), 201
    
    except sqlite3.IntegrityError as e:
        conn.close()
        return jsonify({'success': False, 'error': 'ID number already exists'}), 400
    except Exception as e:
        conn.close()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/students/<int:student_id>', methods=['DELETE'])
def delete_student(student_id):
    """Delete a student by ID"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
    
    if cursor.rowcount > 0:
        conn.commit()
        conn.close()
        return jsonify({'success': True}), 200
    else:
        conn.close()
        return jsonify({'success': False, 'error': 'Student not found'}), 404

if __name__ == '__main__':
    app.run(debug=True)