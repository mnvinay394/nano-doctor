from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
from utils.auth import token_required
from datetime import date
import mysql.connector

profile_bp = Blueprint('profile_bp', __name__)

def calculate_age(born):
    today = date.today()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))

@profile_bp.route('/api/profile', methods=['GET'])
@token_required
def get_profile(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get user basic info
        cursor.execute('''
            SELECT id, name, email, date_of_birth, gender, created_at 
            FROM users WHERE id = %s
        ''', (current_user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'message': 'User not found!'}), 404
            
        # Get profile info
        cursor.execute('''
            SELECT weight, activity_level, dietary_preferences, sleep_target, daily_routine 
            FROM user_profiles WHERE user_id = %s
        ''', (current_user_id,))
        profile = cursor.fetchone()
        
        # Calculate age
        age = calculate_age(user['date_of_birth'])
        
        # Convert date to string for JSON serialization
        user['date_of_birth'] = user['date_of_birth'].strftime('%Y-%m-%d')
        user['created_at'] = user['created_at'].strftime('%Y-%m-%d %H:%M:%S')
        
        return jsonify({
            'id': user['id'],
            'name': user['name'],
            'email': user['email'],
            'date_of_birth': user['date_of_birth'],
            'age': age,
            'gender': user['gender'],
            'created_at': user['created_at'],
            'profile': profile
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@profile_bp.route('/api/profile', methods=['PUT'])
@token_required
def update_profile(current_user_id):
    data = request.get_json()
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Check if profile exists
        cursor.execute('SELECT id FROM user_profiles WHERE user_id = %s', (current_user_id,))
        exists = cursor.fetchone()
        
        weight = data.get('weight')
        if weight == '': weight = None
        
        activity_level = data.get('activity_level', 'Sedentary')
        dietary_preferences = data.get('dietary_preferences', 'None')
        sleep_target = data.get('sleep_target', 8.0)
        
        if exists:
            cursor.execute('''
                UPDATE user_profiles 
                SET weight = %s, activity_level = %s, dietary_preferences = %s, sleep_target = %s
                WHERE user_id = %s
            ''', (weight, activity_level, dietary_preferences, sleep_target, current_user_id))
        else:
            cursor.execute('''
                INSERT INTO user_profiles (user_id, weight, activity_level, dietary_preferences, sleep_target)
                VALUES (%s, %s, %s, %s, %s)
            ''', (current_user_id, weight, activity_level, dietary_preferences, sleep_target))
            
        conn.commit()
        return jsonify({'message': 'Profile updated successfully!'}), 200
        
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()
