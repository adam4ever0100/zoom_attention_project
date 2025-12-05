from flask import Blueprint, render_template, request, jsonify
import jwt
import time
import base64
import numpy as np
import cv2
from config import ZoomConfig
from attention_calculator import AttentionCalculator

zoom_bp = Blueprint('zoom', __name__)
attention_calculator = AttentionCalculator()


def generate_signature(meeting_number, role):
    """
    Generate Zoom Meeting SDK signature
    role: 0 for participant, 1 for host
    """
    try:
        # Token expiration time (2 hours)
        iat = int(time.time()) - 30
        exp = iat + 60 * 60 * 2

        # Signature payload
        payload = {
            'sdkKey': ZoomConfig.ZOOM_SDK_KEY,
            'mn': str(meeting_number),
            'role': role,
            'iat': iat,
            'exp': exp,
            'appKey': ZoomConfig.ZOOM_SDK_KEY,
            'tokenExp': exp
        }

        # Generate JWT token
        signature = jwt.encode(
            payload,
            ZoomConfig.ZOOM_SDK_SECRET,
            algorithm='HS256'
        )

        return signature
    except Exception as e:
        print(f"Error generating signature: {e}")
        return None


@zoom_bp.route('/join_meeting')
def join_meeting_page():
    """Render join meeting form page"""
    return render_template('join_meeting.html')


@zoom_bp.route('/zoom/meeting')
def zoom_meeting():
    """Render Zoom meeting page"""
    return render_template('zoom/meeting.html')


@zoom_bp.route('/zoom/join', methods=['POST'])
def join_meeting():
    """Generate signature and return meeting config"""
    data = request.json

    meeting_number = data.get('meeting_number')
    user_name = data.get('user_name')
    user_email = data.get('user_email', '')
    password = data.get('password', '')
    role = data.get('role', 0)  # 0 = participant, 1 = host

    if not meeting_number or not user_name:
        return jsonify({'error': 'Meeting number and user name are required'}), 400

    # Generate signature
    signature = generate_signature(meeting_number, role)

    if not signature:
        return jsonify({'error': 'Failed to generate signature'}), 500

    print(f"Generated signature for meeting {meeting_number}")
    print(f"User: {user_name}, Role: {role}")

    return jsonify({
        'signature': signature,
        'sdkKey': ZoomConfig.ZOOM_SDK_KEY,
        'meetingNumber': meeting_number,
        'userName': user_name,
        'userEmail': user_email,
        'passWord': password,
        'role': role
    })


@zoom_bp.route('/process_frame', methods=['POST'])
def process_frame():
    """Process captured video frame for attention detection"""
    data = request.json
    frame_data = data.get('frame')
    timestamp = data.get('timestamp')
    user = data.get('user')

    try:
        # Decode base64 image
        img_data = base64.b64decode(frame_data.split(',')[1])
        nparr = np.frombuffer(img_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        # Calculate attention score using your existing calculator
        score, details = attention_calculator.calculate_attention_score(frame)

        print(f"Processed frame from {user}: score={score:.2f}, status={details.get('status')}")

        return jsonify({
            'attention_score': round(score, 3),
            'timestamp': timestamp,
            'status': 'success',
            'details': details
        })

    except Exception as e:
        print(f"Error processing frame: {e}")
        return jsonify({
            'attention_score': 0.0,
            'timestamp': timestamp,
            'status': 'error',
            'error': str(e)
        }), 500