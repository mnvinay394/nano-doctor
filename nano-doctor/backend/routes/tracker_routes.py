from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
from utils.auth import token_required
import mysql.connector

tracker_bp = Blueprint('tracker_bp', __name__)

@tracker_bp.route('/api/hydration', methods=['GET'])
@token_required
def get_hydration(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get profile
        cursor.execute('SELECT weight, activity_level FROM user_profiles WHERE user_id = %s', (current_user_id,))
        profile = cursor.fetchone()
        
        # Get today's record
        cursor.execute('''
            SELECT water_intake, exercise_duration, exercise_intensity 
            FROM daily_health_records 
            WHERE user_id = %s AND record_date = CURDATE()
        ''', (current_user_id,))
        today = cursor.fetchone()
        
        # Calculate target
        weight = float(profile['weight'] or 70.0) # Default 70kg if not set
        base_target = weight * 0.035 # 35ml per kg
        
        # Add for activity level
        activity_multiplier = {
            'Sedentary': 0,
            'Lightly Active': 0.2,
            'Moderately Active': 0.4,
            'Very Active': 0.7,
            'Super Active': 1.0
        }
        target = base_target + activity_multiplier.get(profile['activity_level'], 0)
        
        # Add for today's exercise
        if today and today['exercise_duration']:
            ex_dur = float(today['exercise_duration'])
            intensity_mult = {'Low': 1, 'Medium': 1.5, 'High': 2}.get(today['exercise_intensity'], 1)
            # Add ~300ml per 30 mins of moderate exercise
            target += (ex_dur / 30) * 0.3 * intensity_mult
            
        target = round(target, 1)
        consumed = float(today['water_intake']) if today and today['water_intake'] else 0.0
        remaining = round(max(0, target - consumed), 1)
        
        alert_msg = None
        if consumed < target * 0.5:
            alert_msg = "💧 Your recorded water intake is currently below your estimated daily target."
            
        return jsonify({
            'target': target,
            'consumed': consumed,
            'remaining': remaining,
            'alert': alert_msg,
            'disclaimer': "This is an estimated target based on your weight and activity. It is not a medical prescription."
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@tracker_bp.route('/api/water', methods=['POST'])
@token_required
def update_water(current_user_id):
    data = request.get_json()
    record_date = data.get('record_date')
    amount = data.get('amount')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute(
            'SELECT id FROM daily_health_records WHERE user_id = %s AND record_date = %s',
            (current_user_id, record_date)
        )
        if cursor.fetchone():
            cursor.execute('''
                UPDATE daily_health_records SET water_intake = %s 
                WHERE user_id = %s AND record_date = %s
            ''', (amount, current_user_id, record_date))
        else:
            cursor.execute('''
                INSERT INTO daily_health_records (user_id, record_date, water_intake) 
                VALUES (%s, %s, %s)
            ''', (current_user_id, record_date, amount))
            
        conn.commit()
        return jsonify({'message': 'Water updated successfully'}), 200
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@tracker_bp.route('/api/sleep', methods=['GET'])
@token_required
def get_sleep(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get profile
        cursor.execute('SELECT sleep_target FROM user_profiles WHERE user_id = %s', (current_user_id,))
        profile = cursor.fetchone()
        
        # Get last 7 days records
        cursor.execute('''
            SELECT record_date, sleep_duration, sleep_quality 
            FROM daily_health_records 
            WHERE user_id = %s AND record_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            ORDER BY record_date ASC
        ''', (current_user_id,))
        records = cursor.fetchall()
        
        target = float(profile['sleep_target'] or 8.0)
        
        # Calculate averages and alerts
        durations = [float(r['sleep_duration'] or 0) for r in records]
        avg_duration = round(sum(durations)/len(durations), 1) if durations else 0
        
        alert_msg = None
        if len(durations) >= 3:
            if all(d < target for d in durations[-3:]):
                alert_msg = "😴 Your recorded sleep duration has been below your personal target for the last 3 days."
                
        # Format dates for chart
        for r in records:
            r['record_date'] = r['record_date'].strftime('%a')
            
        return jsonify({
            'target': target,
            'average': avg_duration,
            'records': records,
            'alert': alert_msg
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@tracker_bp.route('/api/activity', methods=['GET'])
@token_required
def get_activity(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get last 7 days records
        cursor.execute('''
            SELECT record_date, steps, exercise_duration, exercise_intensity 
            FROM daily_health_records 
            WHERE user_id = %s AND record_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            ORDER BY record_date ASC
        ''', (current_user_id,))
        records = cursor.fetchall()
        
        # Calculate averages
        steps_list = [r['steps'] or 0 for r in records]
        ex_list = [r['exercise_duration'] or 0 for r in records]
        
        avg_steps = int(sum(steps_list)/len(steps_list)) if steps_list else 0
        avg_ex = int(sum(ex_list)/len(ex_list)) if ex_list else 0
        
        alert_msg = None
        if len(steps_list) >= 3:
            recent_avg = sum(steps_list[-3:])/3
            if recent_avg < avg_steps * 0.7:
                alert_msg = "🚶 Your activity level is lower than your recent average."
                
        # Format dates
        for r in records:
            r['record_date'] = r['record_date'].strftime('%a')
            
        return jsonify({
            'avg_steps': avg_steps,
            'avg_exercise': avg_ex,
            'records': records,
            'alert': alert_msg
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

