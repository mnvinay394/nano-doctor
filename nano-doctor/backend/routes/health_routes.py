from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
from utils.auth import token_required
import mysql.connector

health_bp = Blueprint('health_bp', __name__)

@health_bp.route('/api/health-checkin', methods=['POST'])
@token_required
def save_health_checkin(current_user_id):
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Check if record for this date already exists
        cursor.execute(
            'SELECT id FROM daily_health_records WHERE user_id = %s AND record_date = %s',
            (current_user_id, data['record_date'])
        )
        
        if cursor.fetchone():
            # Update existing record
            query = '''
                UPDATE daily_health_records SET 
                water_intake=%s, sleep_duration=%s, sleep_quality=%s, steps=%s, 
                exercise_duration=%s, exercise_type=%s, exercise_intensity=%s, 
                mood=%s, stress=%s, heart_rate=%s, body_temperature=%s
                WHERE user_id=%s AND record_date=%s
            '''
            cursor.execute(query, (
                data.get('water_intake', 0), data.get('sleep_duration', 0), data.get('sleep_quality', 'Good'),
                data.get('steps', 0), data.get('exercise_duration', 0), data.get('exercise_type'),
                data.get('exercise_intensity', 'Low'), data.get('mood', 'Neutral'), data.get('stress', 'Low'),
                data.get('heart_rate'), data.get('body_temperature'),
                current_user_id, data['record_date']
            ))
        else:
            # Insert new record
            query = '''
                INSERT INTO daily_health_records (
                    user_id, record_date, water_intake, sleep_duration, sleep_quality, 
                    steps, exercise_duration, exercise_type, exercise_intensity, 
                    mood, stress, heart_rate, body_temperature
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            '''
            cursor.execute(query, (
                current_user_id, data['record_date'],
                data.get('water_intake', 0), data.get('sleep_duration', 0), data.get('sleep_quality', 'Good'),
                data.get('steps', 0), data.get('exercise_duration', 0), data.get('exercise_type'),
                data.get('exercise_intensity', 'Low'), data.get('mood', 'Neutral'), data.get('stress', 'Low'),
                data.get('heart_rate'), data.get('body_temperature')
            ))
            
        conn.commit()
        return jsonify({'message': 'Check-in saved successfully!'}), 201
        
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

def calculate_wellness_score(record, profile):
    """
    Project-defined wellness indicator, not a medical score.
    Weights: Hydration (20), Sleep (25), Activity (25), Mood/Stress Recovery (30)
    """
    if not record:
        return {'total': 0, 'hydration': 0, 'sleep': 0, 'activity': 0, 'recovery': 0}
        
    score = {'hydration': 0, 'sleep': 0, 'activity': 0, 'recovery': 0}
    
    # Hydration (Target ~ 2.5L, max 20 pts)
    water = float(record['water_intake'] or 0)
    score['hydration'] = min(20, int((water / 2.5) * 20))
    
    # Sleep (Target from profile, max 25 pts)
    sleep_target = float(profile['sleep_target'] or 8.0)
    sleep_dur = float(record['sleep_duration'] or 0)
    sleep_ratio = min(1.0, sleep_dur / sleep_target)
    sleep_qual_mult = {'Poor': 0.6, 'Fair': 0.8, 'Good': 1.0, 'Excellent': 1.1}.get(record['sleep_quality'], 1.0)
    score['sleep'] = min(25, int(25 * sleep_ratio * sleep_qual_mult))
    
    # Activity (Steps target ~ 8000, max 15 pts + Exercise max 10 pts = 25 pts)
    steps = int(record['steps'] or 0)
    step_score = min(15, int((steps / 8000) * 15))
    ex_dur = int(record['exercise_duration'] or 0)
    ex_score = min(10, int((ex_dur / 30) * 10))
    score['activity'] = step_score + ex_score
    
    # Recovery (Mood & Stress, max 30 pts)
    mood_pts = {'Very Bad': 2, 'Bad': 5, 'Neutral': 10, 'Good': 13, 'Excellent': 15}.get(record['mood'], 10)
    stress_pts = {'High': 2, 'Medium': 8, 'Low': 15}.get(record['stress'], 10)
    score['recovery'] = mood_pts + stress_pts
    
    score['total'] = score['hydration'] + score['sleep'] + score['activity'] + score['recovery']
    
    # Calculate percentages for the UI rings (out of 100 per category)
    score['hydration_pct'] = int((score['hydration'] / 20) * 100)
    score['sleep_pct'] = int((score['sleep'] / 25) * 100)
    score['activity_pct'] = int((score['activity'] / 25) * 100)
    score['recovery_pct'] = int((score['recovery'] / 30) * 100)
    
    return score

@health_bp.route('/api/dashboard', methods=['GET'])
@token_required
def get_dashboard_summary(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get user profile for targets
        cursor.execute('SELECT * FROM user_profiles WHERE user_id = %s', (current_user_id,))
        profile = cursor.fetchone()
        
        # Get today's record
        cursor.execute(
            'SELECT * FROM daily_health_records WHERE user_id = %s AND record_date = CURDATE()',
            (current_user_id,)
        )
        today_record = cursor.fetchone()
        
        if not today_record:
            return jsonify({
                'message': 'No data for today yet.',
                'has_data': False,
                'score': calculate_wellness_score(None, profile)
            }), 200
            
        score = calculate_wellness_score(today_record, profile)
        
        return jsonify({
            'has_data': True,
            'score': score,
            'summary': {
                'water_intake': float(today_record['water_intake']),
                'sleep_duration': float(today_record['sleep_duration']),
                'steps': today_record['steps'],
                'exercise_duration': today_record['exercise_duration']
            }
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()
