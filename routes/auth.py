from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from models import Admin, Student, Company
import re

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    return render_template('index.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', '')

        user = None
        if role == 'admin':
            user = Admin.query.filter_by(email=email).first()
        elif role == 'student':
            user = Student.query.filter_by(email=email).first()
            if user and user.is_blacklisted:
                flash('Your account has been blacklisted. Contact admin.', 'error')
                return render_template('login.html')
        elif role == 'company':
            user = Company.query.filter_by(email=email).first()
            if user:
                if user.is_blacklisted:
                    flash('Your company has been blacklisted. Contact admin.', 'error')
                    return render_template('login.html')
                if user.approval_status == 'Pending':
                    flash('Your registration is pending admin approval.', 'warning')
                    return render_template('login.html')
                if user.approval_status == 'Rejected':
                    flash('Your registration was rejected. Contact admin.', 'error')
                    return render_template('login.html')

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash(f'Welcome back, {user.full_name if hasattr(user, "full_name") else user.company_name}!', 'success')
            return redirect(url_for(f'{role}.dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')

    return render_template('login.html')


@auth_bp.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        student_id = request.form.get('student_id', '').strip()
        phone = request.form.get('phone', '').strip()
        department = request.form.get('department', '').strip()
        cgpa = request.form.get('cgpa', 0)
        graduation_year = request.form.get('graduation_year', '')

        if not all([full_name, email, password, student_id]):
            flash('Please fill all required fields.', 'error')
            return render_template('register_student.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register_student.html')

        if Student.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('register_student.html')

        if Student.query.filter_by(student_id=student_id).first():
            flash('Student ID already registered.', 'error')
            return render_template('register_student.html')

        try:
            student = Student(
                full_name=full_name,
                email=email,
                password=generate_password_hash(password),
                student_id=student_id,
                phone=phone,
                department=department,
                cgpa=float(cgpa) if cgpa else 0.0,
                graduation_year=int(graduation_year) if graduation_year else None
            )
            db.session.add(student)
            db.session.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('Registration failed. Please try again.', 'error')

    return render_template('register_student.html')


@auth_bp.route('/register/company', methods=['GET', 'POST'])
def register_company():
    if request.method == 'POST':
        company_name = request.form.get('company_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        hr_contact = request.form.get('hr_contact', '').strip()
        hr_phone = request.form.get('hr_phone', '').strip()
        website = request.form.get('website', '').strip()
        industry = request.form.get('industry', '').strip()
        description = request.form.get('description', '').strip()

        if not all([company_name, email, password]):
            flash('Please fill all required fields.', 'error')
            return render_template('register_company.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register_company.html')

        if Company.query.filter_by(email=email).first():
            flash('Email already registered.', 'error')
            return render_template('register_company.html')

        try:
            company = Company(
                company_name=company_name,
                email=email,
                password=generate_password_hash(password),
                hr_contact=hr_contact,
                hr_phone=hr_phone,
                website=website,
                industry=industry,
                description=description,
                approval_status='Pending'
            )
            db.session.add(company)
            db.session.commit()
            flash('Registration submitted! Await admin approval before logging in.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('Registration failed. Please try again.', 'error')

    return render_template('register_company.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
