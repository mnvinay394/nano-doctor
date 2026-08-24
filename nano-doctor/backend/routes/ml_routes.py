from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
from utils.auth import token_required
from ml.pattern_analysis import generate_insights
import mysql.connector
import pandas as pd

ml_bp = Blueprint('ml_bp', __name__)

@ml_bp.route('/api/insights', methods=['GET'])
@token_required
def get_insights(current_user_id):
    conn = get_db_connection()
    try:
        # Fetch all historical data for the user
        query = '''
            SELECT record_date, water_intake, sleep_duration, steps, exercise_duration, stress, mood
            FROM daily_health_records
            WHERE user_id = %s
            ORDER BY record_date ASC
        '''
        df = pd.read_sql(query, conn, params=(current_user_id,))
        
        # Generate Insights
        insights = generate_insights(df)
        
        return jsonify({'insights': insights}), 200
        
    except Exception as e:
        return jsonify({'message': 'Error generating insights.', 'error': str(e)}), 500
    finally:
        conn.close()

@ml_bp.route('/api/trends', methods=['GET'])
@token_required
def get_trends(current_user_id):
    days = request.args.get('days', 7, type=int)
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute('''
            SELECT record_date, water_intake, sleep_duration, steps, exercise_duration 
            FROM daily_health_records 
            WHERE user_id = %s AND record_date >= DATE_SUB(CURDATE(), INTERVAL %s DAY)
            ORDER BY record_date ASC
        ''', (current_user_id, days))
        records = cursor.fetchall()
        
        # Format dates
        for r in records:
            r['record_date'] = r['record_date'].strftime('%Y-%m-%d')
            
        return jsonify({'records': records, 'days': days}), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()
