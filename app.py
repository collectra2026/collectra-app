"""COLLECTRA — Application Flask principale"""
from flask import Flask
from controllers.auth_controller import auth_bp
from controllers.femme_controller import femme_bp
from controllers.directrice_controller import directrice_bp
from controllers.api_controller import api_bp
import os

app = Flask(__name__)
app.secret_key = "collectra_secret_2026"

# Enregistrer les blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(femme_bp)
app.register_blueprint(directrice_bp)
app.register_blueprint(api_bp)

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
