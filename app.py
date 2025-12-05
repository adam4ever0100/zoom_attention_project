import os
import base64
import time
import csv
import numpy as np
import cv2
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session, Response
from flask_socketio import SocketIO, emit, join_room, leave_room
from collections import defaultdict
from io import StringIO
from attention_calculator import AttentionCalculator
from utils import log_attention, get_attention_summary, export_report
from zoom_routes import zoom_bp

# ==================== Configuration ====================
# Create Flask app FIRST
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Register Zoom blueprint AFTER creating app
app.register_blueprint(zoom_bp)

users = {
    'teacher': {'password': 'teacher123', 'role': 'teacher'},
    'student1': {'password': 'student123', 'role': 'student'},
    'student2': {'password': 'student123', 'role': 'student'},
    'student3': {'password': 'student123', 'role': 'student'},
}

attention_data = defaultdict(list)
current_attention = {}
active_students = set()

attention_calculator = AttentionCalculator()

# ==================== Flask Routes ====================
@app.route('/')
def index():
    if 'username' in session:
        if session.get('role') == 'teacher':
            return render_template('teacher.html')
        else:
            return render_template('student.html', username=session['username'])
    return render_template('login.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username in users and users[username]['password'] == password:
            session['username'] = username
            session['role'] = users[username]['role']
            return index()
        return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return render_template('login.html')

@app.route('/api/summary')
def api_summary():
    return jsonify(get_attention_summary(attention_data, current_attention))

@app.route('/api/export')
def api_export():
    report = export_report(attention_data, current_attention)
    return Response(report, mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment;filename=attention_report.csv'})

# ==================== SocketIO Events ====================
@socketio.on('connect')
def handle_connect():
    print(f'Client connected: {request.sid}')

@socketio.on('disconnect')
def handle_disconnect():
    username = session.get('username')
    if username and username in active_students:
        active_students.remove(username)
        emit('student_left', {'username': username}, room='teacher')

@socketio.on('join')
def handle_join(data):
    username = data['username']
    role = data['role']
    if role == 'teacher':
        join_room('teacher')
    else:
        active_students.add(username)
        join_room('students')
        emit('student_joined', {'username': username}, room='teacher')

@socketio.on('frame')
def handle_frame(data):
    username = data['username']
    frame_data = data['frame']
    try:
        img_data = base64.b64decode(frame_data.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        score, details = attention_calculator.calculate_attention_score(frame)

        timestamp = time.time()
        attention_data[username].append((timestamp, score))
        current_attention[username] = score

        cutoff_time = timestamp - 300
        attention_data[username] = [(t, s) for t, s in attention_data[username] if t > cutoff_time]

        log_attention(username, score, details)

        result = {
            'username': username,
            'score': round(score, 3),
            'details': details,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        }

        emit('attention_result', result, room=request.sid)
        emit('attention_result', result, room='teacher')

    except Exception as e:
        print(f'Error processing frame: {e}')
        emit('error', {'message': str(e)}, room=request.sid)

# ==================== Main ====================
if __name__ == '__main__':
    print("\nServer running at: http://localhost:5000\n")
    socketio.run(app, debug=True, host='0.0.0.0', port=5001, allow_unsafe_werkzeug=True)