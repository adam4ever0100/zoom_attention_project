import numpy as np
import cv2
import mediapipe as mp

mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

class AttentionCalculator:
    NOSE_TIP = 1
    CHIN = 152
    LEFT_EYE = 33
    RIGHT_EYE = 263
    LEFT_MOUTH = 61
    RIGHT_MOUTH = 291
    LEFT_IRIS = [474, 475, 476, 477]
    RIGHT_IRIS = [469, 470, 471, 472]

    def __init__(self):
        self.prev_pitch = 0
        self.prev_yaw = 0

    def calculate_head_pose(self, landmarks, image_shape):
        h, w = image_shape[:2]
        model_points = np.array([
            (0.0, 0.0, 0.0),
            (0.0, -330.0, -65.0),
            (-225.0, 170.0, -135.0),
            (225.0, 170.0, -135.0),
            (-150.0, -150.0, -125.0),
            (150.0, -150.0, -125.0)
        ])
        image_points = np.array([
            (landmarks[self.NOSE_TIP].x * w, landmarks[self.NOSE_TIP].y * h),
            (landmarks[self.CHIN].x * w, landmarks[self.CHIN].y * h),
            (landmarks[self.LEFT_EYE].x * w, landmarks[self.LEFT_EYE].y * h),
            (landmarks[self.RIGHT_EYE].x * w, landmarks[self.RIGHT_EYE].y * h),
            (landmarks[self.LEFT_MOUTH].x * w, landmarks[self.LEFT_MOUTH].y * h),
            (landmarks[self.RIGHT_MOUTH].x * w, landmarks[self.RIGHT_MOUTH].y * h)
        ], dtype="double")

        focal_length = w
        center = (w / 2, h / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype="double")

        success, rotation_vector, translation_vector = cv2.solvePnP(
            model_points, image_points, camera_matrix, np.zeros((4, 1)), flags=cv2.SOLVEPNP_ITERATIVE
        )
        rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
        pitch = np.degrees(np.arcsin(-rotation_matrix[2][0]))
        yaw = np.degrees(np.arctan2(rotation_matrix[1][0], rotation_matrix[0][0]))
        roll = np.degrees(np.arctan2(rotation_matrix[2][1], rotation_matrix[2][2]))

        pitch = 0.7 * self.prev_pitch + 0.3 * pitch
        yaw = 0.7 * self.prev_yaw + 0.3 * yaw
        self.prev_pitch, self.prev_yaw = pitch, yaw

        return pitch, yaw, roll

    def calculate_iris_position(self, landmarks, image_shape):
        h, w = image_shape[:2]
        left_iris_x = np.mean([landmarks[i].x for i in self.LEFT_IRIS]) * w
        right_iris_x = np.mean([landmarks[i].x for i in self.RIGHT_IRIS]) * w
        left_eye_left = (landmarks[33].x * w)
        left_eye_right = (landmarks[133].x * w)
        right_eye_left = (landmarks[362].x * w)
        right_eye_right = (landmarks[263].x * w)

        left_ratio = (left_iris_x - left_eye_left) / (left_eye_right - left_eye_left + 1e-6)
        right_ratio = (right_iris_x - right_eye_left) / (right_eye_right - right_eye_left + 1e-6)
        gaze_offset_x = abs((left_ratio + right_ratio) / 2 - 0.5)
        return gaze_offset_x

    def calculate_attention_score(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_mesh.process(rgb)
        if not results.multi_face_landmarks:
            return 0.0, {'status': 'No face detected'}

        landmarks = results.multi_face_landmarks[0].landmark
        pitch, yaw, roll = self.calculate_head_pose(landmarks, frame.shape)
        gaze_offset = self.calculate_iris_position(landmarks, frame.shape)

        yaw_score = max(0, 1 - abs(yaw) / 30)
        pitch_score = max(0, 1 - abs(pitch) / 20)
        head_pose_score = (yaw_score + pitch_score) / 2
        gaze_score = max(0, 1 - gaze_offset * 3)
        attention_score = head_pose_score * 0.6 + gaze_score * 0.4
        attention_score = max(0.0, min(1.0, attention_score))

        status = 'Attentive' if attention_score >= 0.7 else \
                 'Partially Attentive' if attention_score >= 0.4 else 'Distracted'

        details = {'pitch': round(pitch, 2), 'yaw': round(yaw, 2),
                   'gaze_offset': round(gaze_offset, 3), 'status': status}
        return attention_score, details
