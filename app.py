# Import Required Modules
import os
from flask import Flask, jsonify
from dotenv import load_dotenv
from routes.auth import auth_bp
from routes.devices import devices_bp
from routes.movements import movements_bp
from routes.requests import requests_bp


# Load Environment Variables
load_dotenv()


# Create a Flask Application
app = Flask(__name__)


# Configure Secret Key
app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

# Register Authentication Blueprint
app.register_blueprint(auth_bp)
app.register_blueprint(devices_bp)
app.register_blueprint(movements_bp)
app.register_blueprint(requests_bp)

# Home Route
@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Welcome to IT Device Loan System"}), 200


# Run the Application
if __name__ == "__main__":
    app.run(debug=True)