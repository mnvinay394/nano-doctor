import mysql.connector
import datetime
import random
import bcrypt
from config import Config

def generate_demo_data():
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB
    )
    cursor = conn.cursor(dictionary=True)
    
    try:
        print("Generating demo data...")
        
        # 1. Insert/Get Demo User
        cursor.execute("SELECT id FROM users WHERE email = 'demo@nano.com'")
        user = cursor.fetchone()
        
        if not user:
            password_bytes = 'password'.encode('utf-8')
            salt = bcrypt.gensalt()
            hashed_pw = bcrypt.hashpw(password_bytes, salt).decode('utf-8')
            
            cursor.execute('''
                INSERT INTO users (name, email, password_hash) 
                VALUES ('Demo User', 'demo@nano.com', %s)
            ''', (hashed_pw,))
            user_id = cursor.lastrowid
            
            # Setup Profile
            cursor.execute('''
                INSERT INTO user_profiles (user_id, age, gender, weight, activity_level, dietary_preferences, water_target, sleep_target, daily_steps_target)
                VALUES (%s, 30, 'Non-Binary', 75, 'Moderately Active', 'Vegetarian', 2.5, 8.0, 10000)
            ''', (user_id,))
        else:
            user_id = user['id']
            print("Demo user already exists. ID:", user_id)
            
            # Force update password to ensure it uses bcrypt (in case it was created with werkzeug earlier)
            password_bytes = 'password'.encode('utf-8')
            salt = bcrypt.gensalt()
            hashed_pw = bcrypt.hashpw(password_bytes, salt).decode('utf-8')
            cursor.execute('UPDATE users SET password_hash = %s WHERE id = %s', (hashed_pw, user_id))
            
            # Clear old records for this user to regenerate fresh 30 days
            cursor.execute('DELETE FROM daily_health_records WHERE user_id = %s', (user_id,))
            cursor.execute('DELETE FROM symptom_records WHERE user_id = %s', (user_id,))
            cursor.execute('DELETE FROM food_logs WHERE user_id = %s', (user_id,))
            cursor.execute('DELETE FROM nutrition_records WHERE user_id = %s', (user_id,))
            
        # 2. Insert standard Symptoms
        standard_symptoms = [
            'Headache', 'Fatigue', 'Fever', 'Cough', 'Nausea', 'Dizziness', 'Muscle pain', 'Sore throat', 'Stomach discomfort'
        ]
        for sym in standard_symptoms:
            cursor.execute('SELECT id FROM symptoms WHERE name = %s', (sym,))
            if not cursor.fetchone():
                cursor.execute('INSERT INTO symptoms (name) VALUES (%s)', (sym,))
                
        # 3. Generate 30 days of data ending today
        today = datetime.date.today()
        
        for i in range(30):
            record_date = today - datetime.timedelta(days=29-i)
            
            # Simulate a slight downward trend in sleep and water to trigger AI alerts
            base_sleep = 8.5 - (i * 0.1) # Drops from 8.5 to ~5.5
            sleep = max(4.0, base_sleep + random.uniform(-0.5, 0.5))
            
            base_water = 3.0 - (i * 0.05) # Drops from 3.0 to ~1.5
            water = max(1.0, base_water + random.uniform(-0.3, 0.3))
            
            steps = int(random.gauss(8000, 2000))
            ex_dur = int(random.gauss(30, 15)) if steps > 6000 else 0
            stress = random.choice(['Low', 'Medium', 'Medium', 'High'])
            
            cursor.execute('''
                INSERT INTO daily_health_records (user_id, record_date, water_intake, sleep_duration, sleep_quality, steps, exercise_duration, exercise_intensity, stress)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                user_id, record_date, round(water, 1), round(sleep, 1), 
                random.choice(['Good', 'Fair', 'Poor']),
                max(0, steps), max(0, ex_dur), random.choice(['Low', 'Medium', 'High']), stress
            ))
            
            # 4. Generate random food log
            cursor.execute('''
                INSERT INTO food_logs (user_id, meal_type, food_name, quantity, record_date)
                VALUES (%s, %s, %s, %s, %s)
            ''', (user_id, 'Lunch', random.choice(['Spinach Salad', 'Grilled Chicken', 'Tofu Bowl']), '1 serving', record_date))
            
            # Generate dummy nutrition
            cursor.execute('''
                INSERT INTO nutrition_records (user_id, record_date, protein, fiber, calcium, iron, vitamin_c, vitamin_d, vitamin_b12)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                user_id, record_date, 
                random.choice(['Low', 'Adequate', 'High']),
                random.choice(['Low', 'Adequate', 'High']),
                random.choice(['Low', 'Adequate', 'High']),
                random.choice(['Low', 'Adequate', 'High']),
                random.choice(['Low', 'Adequate', 'High']),
                random.choice(['Low', 'Adequate', 'High']),
                random.choice(['Low', 'Adequate', 'High'])
            ))
            
            # 5. Generate occasional symptom
            if random.random() < 0.2:
                cursor.execute('SELECT id FROM symptoms ORDER BY RAND() LIMIT 1')
                sym_id = cursor.fetchone()['id']
                cursor.execute('''
                    INSERT INTO symptom_records (user_id, symptom_id, severity, duration, frequency, record_date)
                    VALUES (%s, %s, %s, %s, %s, %s)
                ''', (user_id, sym_id, random.choice(['Mild', 'Moderate', 'Severe']), '2 hours', 'Sometimes', record_date))
                
        conn.commit()
        print("Demo data generated successfully!")
        print("Login with: demo@nano.com / password")
        
    except mysql.connector.Error as err:
        print("Error:", err)
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    generate_demo_data()
