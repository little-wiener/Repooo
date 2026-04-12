from flask import Flask
from extensions import db, login_manager
from models import Admin, Student, Company
import os

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'placement_portal_secret_2024'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///placement.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.company import company_bp
    from routes.student import student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(company_bp, url_prefix='/company')
    app.register_blueprint(student_bp, url_prefix='/student')

    with app.app_context():
        db.create_all()
        seed_admin()

    return app

def seed_admin():
    from models import Admin
    from werkzeug.security import generate_password_hash
    if not Admin.query.first():
        admin = Admin(
            username='admin',
            email='admin@placement.edu',
            password=generate_password_hash('admin123'),
            full_name='Placement Cell Admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin seeded: admin@placement.edu / admin123")

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
