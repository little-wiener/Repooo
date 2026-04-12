from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()

@login_manager.user_loader
def load_user(user_id):
    from models import Admin, Student, Company
    # user_id format: "role_id"
    if '_' not in str(user_id):
        return None
    role, uid = user_id.split('_', 1)
    uid = int(uid)
    if role == 'admin':
        return Admin.query.get(uid)
    elif role == 'student':
        return Student.query.get(uid)
    elif role == 'company':
        return Company.query.get(uid)
    return None
