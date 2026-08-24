from flask import Flask, jsonify
from flask_cors import CORS
from config import Config

# Initialize Flask App
app = Flask(__name__)
app.config.from_object(Config)

# Enable CORS (Cross-Origin Resource Sharing)
CORS(app)

# Import and Register Blueprints
from routes.auth_routes import auth_bp
from routes.profile_routes import profile_bp
from routes.health_routes import health_bp
from routes.tracker_routes import tracker_bp
from routes.nutrition_routes import nutrition_bp
from routes.symptoms_routes import symptoms_bp
from routes.ml_routes import ml_bp
from routes.admin_routes import admin_bp

app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(health_bp)
app.register_blueprint(tracker_bp)
app.register_blueprint(nutrition_bp)
app.register_blueprint(symptoms_bp)
app.register_blueprint(ml_bp)
app.register_blueprint(admin_bp)

@app.route('/', methods=['GET'])
def index():
    return jsonify({"message": "Welcome to the Nano-Doctor API!"}), 200

# Error Handlers
@app.errorhandler(404)
def not_found_error(error):
    return jsonify({"message": "Resource not found."}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({"message": "An internal server error occurred."}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
