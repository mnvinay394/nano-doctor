from flask import Blueprint, request, jsonify
import bcrypt
from utils.db import get_db_connection
from utils.auth import generate_token
import mysql.connector

auth_bp = Blueprint('auth_bp', __name__)

@auth_bp.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    # Basic validation
    required_fields = ['name', 'email', 'password', 'date_of_birth', 'gender']
    for field in required_fields:
        if field not in data or not data[field]:
            return jsonify({'message': f'Missing field: {field}'}), 400
            
    # Optional fields for profile
    weight = data.get('weight', None)
    activity_level = data.get('activity_level', 'Sedentary')
    
    # Hash password
    password_bytes = data['password'].encode('utf-8')
    salt = bcrypt.gensalt()
    password_hash = bcrypt.hashpw(password_bytes, salt).decode('utf-8')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Check if email exists
        cursor.execute('SELECT id FROM users WHERE email = %s', (data['email'],))
        if cursor.fetchone():
            return jsonify({'message': 'Email already registered!'}), 409
            
        # Start transaction
        conn.start_transaction()
        
        # Insert user
        cursor.execute(
            '''INSERT INTO users (name, email, password_hash, date_of_birth, gender) 
               VALUES (%s, %s, %s, %s, %s)''',
            (data['name'], data['email'], password_hash, data['date_of_birth'], data['gender'])
        )
        user_id = cursor.lastrowid
        
        # Insert initial user profile
        cursor.execute(
            '''INSERT INTO user_profiles (user_id, weight, activity_level) 
               VALUES (%s, %s, %s)''',
            (user_id, weight, activity_level)
        )
        
        conn.commit()
        
        # Generate token
        token = generate_token(user_id)
        
        return jsonify({
            'message': 'Registration successful!',
            'token': token,
            'user': {
                'id': user_id,
                'name': data['name'],
                'email': data['email']
            }
        }), 201
        
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'message': 'Email and password are required!'}), 400
        
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute('SELECT * FROM users WHERE email = %s', (data['email'],))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'message': 'Invalid credentials!'}), 401
            
        # Check password
        if bcrypt.checkpw(data['password'].encode('utf-8'), user['password_hash'].encode('utf-8')):
            token = generate_token(user['id'])
            return jsonify({
                'message': 'Login successful!',
                'token': token,
                'user': {
                    'id': user['id'],
                    'name': user['name'],
                    'email': user['email']
                }
            }), 200
        else:
            return jsonify({'message': 'Invalid credentials!'}), 401
            
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.'}), 500
    finally:
        cursor.close()
        conn.close()
