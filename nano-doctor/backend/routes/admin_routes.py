from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
import mysql.connector

admin_bp = Blueprint('admin_bp', __name__)

# Basic middleware for admin (for demo purposes we use a simple header check, in production use JWT with roles)
def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        auth = request.headers.get('Admin-Secret')
        if auth != 'nano_admin_123': # Simple hardcoded secret for project demo
            return jsonify({'message': 'Unauthorized'}), 403
        return f(*args, **kwargs)
    return decorated

@admin_bp.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_stats():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Total Users
        cursor.execute('SELECT COUNT(*) as count FROM users')
        total_users = cursor.fetchone()['count']
        
        # Today's Checkins
        cursor.execute('SELECT COUNT(*) as count FROM daily_health_records WHERE record_date = CURDATE()')
        today_checkins = cursor.fetchone()['count']
        
        # Total Symptoms Logged
        cursor.execute('SELECT COUNT(*) as count FROM symptom_records')
        total_symptoms = cursor.fetchone()['count']
        
        # Recent Users
        cursor.execute('SELECT id, name, email, created_at FROM users ORDER BY created_at DESC LIMIT 5')
        recent_users = cursor.fetchall()
        for u in recent_users:
            u['created_at'] = u['created_at'].strftime('%Y-%m-%d %H:%M')
            
        return jsonify({
            'total_users': total_users,
            'today_checkins': today_checkins,
            'total_symptoms': total_symptoms,
            'recent_users': recent_users
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()
