# Import Required Modules
import os
from flask import Flask, jsonify, request
from dotenv import load_dotenv
from routes.auth import auth_bp
from routes.devices import devices_bp
from routes.movements import movements_bp
from routes.requests import requests_bp
from routes.it_officer import it_officer_bp
from routes.signatures import signatures_bp
from routes.pages import pages_bp
from routes.reports import reports_bp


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
app.register_blueprint(it_officer_bp)
app.register_blueprint(signatures_bp)
app.register_blueprint(pages_bp)
app.register_blueprint(reports_bp)

# Handle Not Found Errors
@app.errorhandler(404)
def handle_not_found(error):

    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint not found"}), 404

    return error


# Handle Method Not Allowed Errors
@app.errorhandler(405)
def handle_method_not_allowed(error):

    if request.path.startswith("/api/"):
        response = jsonify({"error": "Method not allowed"})
        response.status_code = 405
        response.headers["Allow"] = ", ".join(error.valid_methods or [])
        return response

    return error

# Run the Application
if __name__ == "__main__":
    app.run(debug=True)