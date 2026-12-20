# Import Flask Components
from flask import Flask, jsonify


# Create a Flask Application
app = Flask(__name__)


# Home Route
@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Welcome to IT Device Loan System"}), 200


# Run the Application
if __name__ == "__main__":
    app.run(debug=True)