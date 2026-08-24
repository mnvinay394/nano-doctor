from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
from utils.auth import token_required
import mysql.connector

symptoms_bp = Blueprint('symptoms_bp', __name__)

@symptoms_bp.route('/api/symptoms', methods=['GET'])
@token_required
def get_symptoms(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get list of all available symptoms for the dropdown
        cursor.execute('SELECT * FROM symptoms ORDER BY name ASC')
        available_symptoms = cursor.fetchall()
        
        # Get user's logged symptoms (last 30 days)
        cursor.execute('''
            SELECT sr.id, s.name, sr.severity, sr.duration, sr.frequency, sr.record_date 
            FROM symptom_records sr
            JOIN symptoms s ON sr.symptom_id = s.id
            WHERE sr.user_id = %s AND sr.record_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
            ORDER BY sr.record_date DESC
        ''', (current_user_id,))
        records = cursor.fetchall()
        
        # Format date for display
        for r in records:
            r['record_date'] = r['record_date'].strftime('%Y-%m-%d')
            
        return jsonify({
            'available': available_symptoms,
            'records': records
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

def analyze_symptom(symptom_name, user_id, record_date, cursor):
    """
    Very basic heuristic analysis linking symptoms to lifestyle factors.
    """
    analysis_text = ""
    
    # Get last 3 days of health records
    cursor.execute('''
        SELECT water_intake, sleep_duration, stress 
        FROM daily_health_records 
        WHERE user_id = %s AND record_date <= %s 
        ORDER BY record_date DESC LIMIT 3
    ''', (user_id, record_date))
    recent_health = cursor.fetchall()
    
    # Get user profile for targets
    cursor.execute('SELECT weight, sleep_target FROM user_profiles WHERE user_id = %s', (user_id,))
    profile = cursor.fetchone()
    
    if not recent_health or not profile:
        return None
        
    # Check Hydration
    weight = float(profile['weight'] or 70.0)
    target_water = weight * 0.035
    low_water_days = sum(1 for r in recent_health if float(r['water_intake'] or 0) < (target_water * 0.6))
    
    # Check Sleep
    target_sleep = float(profile['sleep_target'] or 8.0)
    low_sleep_days = sum(1 for r in recent_health if float(r['sleep_duration'] or 0) < target_sleep)
    
    # Check Stress
    high_stress_days = sum(1 for r in recent_health if r['stress'] == 'High')
    
    factors = []
    if symptom_name.lower() in ['headache', 'fatigue', 'dizziness']:
        if low_water_days >= 1: factors.append('low hydration')
        if low_sleep_days >= 1: factors.append('reduced sleep')
        if high_stress_days >= 1: factors.append('high stress')
        
    if factors:
        factor_str = " and ".join(factors)
        analysis_text = f"Your recorded {factor_str} may be contributing factors. Symptoms can have many causes, so this result is not a diagnosis."
    else:
        analysis_text = "No clear links to your recently recorded lifestyle factors were identified. Symptoms can have many causes, so this result is not a diagnosis."
        
    return analysis_text

@symptoms_bp.route('/api/symptoms', methods=['POST'])
@token_required
def add_symptom(current_user_id):
    data = request.get_json()
    record_date = data.get('record_date')
    symptom_id = data.get('symptom_id')
    severity = data.get('severity')
    duration = data.get('duration')
    frequency = data.get('frequency')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Check if symptom is 'Other' and we need to add it, but for simplicity, we assume symptom_id is passed.
        cursor.execute('SELECT name FROM symptoms WHERE id = %s', (symptom_id,))
        symptom = cursor.fetchone()
        
        if not symptom:
            return jsonify({'message': 'Invalid symptom selected.'}), 400
            
        cursor.execute('''
            INSERT INTO symptom_records (user_id, symptom_id, severity, duration, frequency, record_date)
            VALUES (%s, %s, %s, %s, %s, %s)
        ''', (current_user_id, symptom_id, severity, duration, frequency, record_date))
        
        # Analyze and return insight
        analysis = analyze_symptom(symptom['name'], current_user_id, record_date, cursor)
        
        conn.commit()
        
        return jsonify({
            'message': 'Symptom logged successfully.',
            'analysis': analysis,
            'severity': severity
        }), 201
        
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()
