# NANO-DOCTOR Dashboard

**“Understand Your Body. Improve Your Routine.”**

Nano-Doctor is an intelligent personal health and wellness monitoring web application. It collects daily health, nutrition, lifestyle, and symptom information to analyze patterns and provide personalized wellness insights. 

**Disclaimer:** Nano-Doctor is a personal wellness tool. It does NOT diagnose diseases or medically confirm vitamin/mineral deficiencies.

## Technology Stack
- **Frontend:** HTML5, CSS3, JavaScript (Vanilla + Fetch API), Bootstrap 5, Chart.js
- **Backend:** Python, Flask, REST APIs
- **Database:** MySQL (via XAMPP)
- **AI/ML:** Python, Pandas, Scikit-Learn

## Installation & Setup Instructions

### 1. Database Setup (XAMPP & MySQL)
1. Install [XAMPP](https://www.apachefriends.org/index.html).
2. Start the **Apache** and **MySQL** modules in the XAMPP Control Panel.
3. Open your browser and go to `http://localhost/phpmyadmin/`.
4. Create a new database named `nano_doctor` (collation `utf8mb4_general_ci`).
5. Select the `nano_doctor` database, go to the **Import** tab.
6. Choose the file `database/schema.sql` located in this project folder and click **Import**.

### 2. Backend Setup (Python & Flask)
1. Install [Python 3.8+](https://www.python.org/downloads/).
2. Open a terminal in the `nano-doctor` project folder.
3. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Mac/Linux:
   source venv/bin/activate
   ```
4. Install the required packages:
   ```bash
   pip install -r requirements.txt
   ```
5. Start the Flask server:
   ```bash
   cd backend
   python app.py
   ```
   The backend will run on `http://127.0.0.1:5000`.

### 3. Running the Frontend
1. The frontend consists of static files. You can open `frontend/index.html` directly in your browser.
2. Alternatively, if you are using VS Code, use the **Live Server** extension to serve the `frontend/` directory.

---
*Developed for BCA Final Year Project.*
