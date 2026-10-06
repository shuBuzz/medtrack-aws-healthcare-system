import os
import logging
from flask import Flask, render_template
from config import Config
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.patient import patient_bp
from routes.doctor import doctor_bp
from utils.auth import get_current_user
from services.dynamodb_service import is_mock_mode

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(patient_bp)
    app.register_blueprint(doctor_bp)

    @app.route('/health')
    def health_check():
        """Health check endpoint for AWS ALB, EC2, and CloudWatch Synthetics."""
        return {
            "status": "healthy",
            "service": "medtrack",
            "mock_mode": is_mock_mode(),
            "region": Config.AWS_REGION
        }, 200

    # Context processors for Jinja2 templates
    @app.context_processor
    def inject_global_vars():
        return {
            'current_user': get_current_user(),
            'is_mock_mode': is_mock_mode(),
            'aws_region': Config.AWS_REGION
        }

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template('base.html', page_title="Page Not Found", error_message="The requested page could not be found."), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template('base.html', page_title="Internal Server Error", error_message="An internal server error occurred. Please try again later."), 500

    return app

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=Config.DEBUG)
