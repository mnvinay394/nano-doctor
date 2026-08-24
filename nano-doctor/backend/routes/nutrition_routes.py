from flask import Blueprint, request, jsonify
from utils.db import get_db_connection
from utils.auth import token_required
import mysql.connector

nutrition_bp = Blueprint('nutrition_bp', __name__)

@nutrition_bp.route('/api/nutrition', methods=['GET'])
@token_required
def get_nutrition(current_user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Get today's food logs
        cursor.execute('''
            SELECT meal_type, food_name, quantity 
            FROM food_logs 
            WHERE user_id = %s AND record_date = CURDATE()
        ''', (current_user_id,))
        food_logs = cursor.fetchall()
        
        # Get today's nutrition estimation
        cursor.execute('''
            SELECT * FROM nutrition_records 
            WHERE user_id = %s AND record_date = CURDATE()
        ''', (current_user_id,))
        nutrition = cursor.fetchone()
        
        if not nutrition:
            # Provide default baseline if not logged
            nutrition = {
                'protein': 'Unknown',
                'fiber': 'Unknown',
                'calcium': 'Unknown',
                'iron': 'Unknown',
                'vitamin_c': 'Unknown',
                'vitamin_d': 'Unknown',
                'vitamin_b12': 'Unknown'
            }
            
        disclaimer = "Dietary information cannot confirm a nutrient deficiency. If you are concerned about deficiency, consider discussing appropriate testing with a qualified healthcare professional."
        
        # Generate insight alerts based on 'Low' tags
        alerts = []
        low_nutrients = [k for k, v in nutrition.items() if v == 'Low']
        if low_nutrients:
            names = [k.replace('_', ' ').title() for k in low_nutrients]
            alerts.append(f"Your recorded diet may provide relatively low {', '.join(names)} intake.")
            
        return jsonify({
            'logs': food_logs,
            'nutrition': nutrition,
            'alerts': alerts,
            'disclaimer': disclaimer
        }), 200
        
    except mysql.connector.Error as err:
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

def estimate_nutrition(logs):
    """
    Very basic heuristic estimation for demonstration purposes.
    Looks for keywords in the food names.
    """
    nutrients = {
        'protein': 0, 'fiber': 0, 'calcium': 0, 
        'iron': 0, 'vitamin_c': 0, 'vitamin_d': 0, 'vitamin_b12': 0
    }
    
    for log in logs:
        food = log['food_name'].lower()
        
        # Protein
        if any(x in food for x in ['meat', 'chicken', 'fish', 'egg', 'tofu', 'beans', 'lentils', 'protein', 'beef', 'pork']):
            nutrients['protein'] += 2
        # Fiber (Fruits, Veg, Grains)
        if any(x in food for x in ['apple', 'banana', 'broccoli', 'spinach', 'oats', 'whole grain', 'bread', 'vegetable', 'fruit']):
            nutrients['fiber'] += 2
        # Calcium (Dairy, greens)
        if any(x in food for x in ['milk', 'cheese', 'yogurt', 'spinach', 'almond']):
            nutrients['calcium'] += 2
        # Iron (Meat, beans, spinach)
        if any(x in food for x in ['meat', 'beef', 'spinach', 'beans', 'lentils', 'iron']):
            nutrients['iron'] += 2
        # Vitamin C (Citrus, berries, peppers)
        if any(x in food for x in ['orange', 'lemon', 'berry', 'pepper', 'tomato', 'fruit', 'apple']):
            nutrients['vitamin_c'] += 2
        # Vitamin D (Fish, egg yolks, fortified milk)
        if any(x in food for x in ['fish', 'salmon', 'egg', 'milk']):
            nutrients['vitamin_d'] += 1
        # Vitamin B12 (Animal products)
        if any(x in food for x in ['meat', 'fish', 'egg', 'milk', 'cheese', 'chicken']):
            nutrients['vitamin_b12'] += 2
            
    # Convert scores to 'Low', 'Adequate', 'High'
    def score_to_status(score, threshold=2):
        if score == 0: return 'Low'
        if score < threshold: return 'Low'
        if score <= threshold + 2: return 'Adequate'
        return 'High'
        
    return {
        'protein': score_to_status(nutrients['protein'], 2),
        'fiber': score_to_status(nutrients['fiber'], 2),
        'calcium': score_to_status(nutrients['calcium'], 2),
        'iron': score_to_status(nutrients['iron'], 2),
        'vitamin_c': score_to_status(nutrients['vitamin_c'], 2),
        'vitamin_d': score_to_status(nutrients['vitamin_d'], 1),
        'vitamin_b12': score_to_status(nutrients['vitamin_b12'], 2)
    }

@nutrition_bp.route('/api/nutrition', methods=['POST'])
@token_required
def add_food_log(current_user_id):
    data = request.get_json()
    record_date = data.get('record_date')
    meal_type = data.get('meal_type')
    food_name = data.get('food_name')
    quantity = data.get('quantity', '')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Insert log
        cursor.execute('''
            INSERT INTO food_logs (user_id, meal_type, food_name, quantity, record_date)
            VALUES (%s, %s, %s, %s, %s)
        ''', (current_user_id, meal_type, food_name, quantity, record_date))
        
        # Get all logs for today to re-estimate nutrition
        cursor.execute('SELECT food_name FROM food_logs WHERE user_id = %s AND record_date = %s', 
                       (current_user_id, record_date))
        all_logs = cursor.fetchall()
        
        est = estimate_nutrition(all_logs)
        
        # Update or Insert nutrition_records
        cursor.execute('SELECT id FROM nutrition_records WHERE user_id = %s AND record_date = %s', 
                       (current_user_id, record_date))
        if cursor.fetchone():
            cursor.execute('''
                UPDATE nutrition_records SET
                protein=%s, fiber=%s, calcium=%s, iron=%s, vitamin_c=%s, vitamin_d=%s, vitamin_b12=%s
                WHERE user_id=%s AND record_date=%s
            ''', (est['protein'], est['fiber'], est['calcium'], est['iron'], 
                  est['vitamin_c'], est['vitamin_d'], est['vitamin_b12'], current_user_id, record_date))
        else:
            cursor.execute('''
                INSERT INTO nutrition_records (user_id, record_date, protein, fiber, calcium, iron, vitamin_c, vitamin_d, vitamin_b12)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (current_user_id, record_date, est['protein'], est['fiber'], est['calcium'], 
                  est['iron'], est['vitamin_c'], est['vitamin_d'], est['vitamin_b12']))
                  
        conn.commit()
        return jsonify({'message': 'Food logged successfully!'}), 201
        
    except mysql.connector.Error as err:
        conn.rollback()
        return jsonify({'message': 'Database error occurred.', 'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()
