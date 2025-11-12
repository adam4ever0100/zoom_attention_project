import os
import csv
from datetime import datetime
from io import StringIO

CSV_FILE = 'attention_log.csv'
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, 'w', newline='') as f:
        csv.writer(f).writerow(['Timestamp', 'Username', 'Score', 'Yaw', 'Pitch', 'Gaze Offset', 'Status'])

def log_attention(username, score, details):
    with open(CSV_FILE, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            username, round(score, 3),
            details.get('yaw', 0), details.get('pitch', 0),
            details.get('gaze_offset', 0), details.get('status', 'Unknown')
        ])

def get_attention_summary(attention_data, current_attention):
    summary = {}
    for user, records in attention_data.items():
        if records:
            scores = [s for _, s in records]
            summary[user] = {
                'average': round(sum(scores) / len(scores), 3),
                'min': round(min(scores), 3),
                'max': round(max(scores), 3),
                'samples': len(scores),
                'current': current_attention.get(user, 0)
            }
    return summary

def export_report(attention_data, current_attention):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(['=== ATTENTION REPORT ==='])
    writer.writerow(['Generated', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
    writer.writerow([])
    writer.writerow(['Student', 'Avg', 'Min', 'Max', 'Samples'])

    for user, stats in get_attention_summary(attention_data, current_attention).items():
        writer.writerow([user, stats['average'], stats['min'], stats['max'], stats['samples']])

    writer.writerow([])
    writer.writerow(['=== DETAILED LOG ==='])
    with open(CSV_FILE, 'r') as f:
        for line in f:
            writer.writerow(line.strip().split(','))
    return output.getvalue()
