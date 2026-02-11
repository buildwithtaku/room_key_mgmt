from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
from typing import Optional
from dotenv import load_dotenv
from flask import Flask

from os import path
import os

load_dotenv() # Load environment variables from .env file

db=SQLAlchemy()
mail = Mail()
def create_app():
    # Initialize Flask app
    app = Flask(__name__)
    
    # Basic configuration - secret key, database URI, mail settings
    app.config['SECRET_KEY'] = 'your_secret_key_here'
    app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///students_keys.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Mail configuration - using Gmail SMTP server
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = os.environ.get('EMAIL_USER')
    app.config['MAIL_PASSWORD'] = os.environ.get('EMAIL_PASS')
    app.config['MAIL_DEFAULT_SENDER'] = os.environ.get('EMAIL_USER')
    
    # Debug email configuration (remove in production)
    print(f"📧 Email configured: {app.config['MAIL_USERNAME']}")
    print(f"📧 Email password set: {'Yes' if app.config['MAIL_PASSWORD'] else 'No'}")
    
    db.init_app(app)
    mail.init_app(app)

    from .auth import auth
    from .views import views
    from .keys import keys
    
    # Register Blueprints 
    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/')
    app.register_blueprint(keys, url_prefix='/')
    
    from .models import Staff, Student, DutySession, Key, KeyLog
    
    with app.app_context():
        create_database(app)
    
    login_manager: LoginManager = LoginManager()
    login_manager.login_view ='auth.login' # type: ignore
    login_manager.init_app(app)
    
    # User loader callback for Flask-Login 
    @login_manager.user_loader
    def load_user(staff_id: str) -> Optional[Staff]: 
        return Staff.query.get(int(staff_id))
    
    # Add no-cache headers to all responses to prevent caching issues with login/logout
    @app.after_request
    def add_no_cache_headers(response):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    
    return app

# Create the database if it doesn't exist 
def create_database(app):
    with app.app_context():
        if not path.exists('instance/students_keys.db'):
            db.create_all()
            print('Created Database')