from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import Student, PlacementDrive, Application, Company
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash
from datetime import date
import os

student_bp = Blueprint('student', __name__)
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'student':
            flash('Student access required.', 'error')
            return redirect(url_for('auth.login'))
        if current_user.is_blacklisted:
            flash('Your account has been blacklisted.', 'error')
            return redirect(url_for('auth.logout'))
        return f(*args, **kwargs)
    return decorated


@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    # All approved drives
    today = date.today()
    approved_drives = PlacementDrive.query.filter_by(status='Approved').filter(
        PlacementDrive.application_deadline >= today
    ).order_by(PlacementDrive.application_deadline.asc()).all()

    # Applied drives
    my_applications = Application.query.filter_by(student_id=current_user.id).order_by(
        Application.application_date.desc()
    ).all()

    applied_drive_ids = {a.drive_id for a in my_applications}

    return render_template('student/dashboard.html',
        approved_drives=approved_drives,
        my_applications=my_applications,
        applied_drive_ids=applied_drive_ids,
        student=current_user
    )


@student_bp.route('/drives')
@login_required
@student_required
def drives():
    today = date.today()
    drives = PlacementDrive.query.filter_by(status='Approved').filter(
        PlacementDrive.application_deadline >= today
    ).order_by(PlacementDrive.application_deadline.asc()).all()
    my_applications = Application.query.filter_by(student_id=current_user.id).all()
    applied_drive_ids = {a.drive_id for a in my_applications}
    return render_template('student/drives.html', drives=drives, applied_drive_ids=applied_drive_ids)


@student_bp.route('/drives/<int:drive_id>')
@login_required
@student_required
def view_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.status != 'Approved':
        flash('This drive is not available.', 'error')
        return redirect(url_for('student.drives'))
    existing = Application.query.filter_by(student_id=current_user.id, drive_id=drive_id).first()
    return render_template('student/view_drive.html', drive=drive, existing_application=existing)


@student_bp.route('/drives/<int:drive_id>/apply', methods=['POST'])
@login_required
@student_required
def apply_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.status != 'Approved':
        flash('This drive is not available.', 'error')
        return redirect(url_for('student.drives'))
    if drive.application_deadline < date.today():
        flash('Application deadline has passed.', 'error')
        return redirect(url_for('student.drives'))

    existing = Application.query.filter_by(student_id=current_user.id, drive_id=drive_id).first()
    if existing:
        flash('You have already applied for this drive.', 'warning')
        return redirect(url_for('student.drives'))

    cover_letter = request.form.get('cover_letter', '').strip()
    application = Application(
        student_id=current_user.id,
        drive_id=drive_id,
        cover_letter=cover_letter,
        status='Applied'
    )
    db.session.add(application)
    db.session.commit()
    flash(f'Successfully applied for {drive.job_title}!', 'success')
    return redirect(url_for('student.applications'))


@student_bp.route('/applications')
@login_required
@student_required
def applications():
    apps = Application.query.filter_by(student_id=current_user.id).order_by(
        Application.application_date.desc()
    ).all()
    return render_template('student/applications.html', applications=apps)


@student_bp.route('/history')
@login_required
@student_required
def history():
    apps = Application.query.filter_by(student_id=current_user.id).order_by(
        Application.application_date.desc()
    ).all()
    return render_template('student/history.html', applications=apps)


@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@student_required
def profile():
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name', '').strip()
        current_user.phone = request.form.get('phone', '').strip()
        current_user.department = request.form.get('department', '').strip()
        cgpa = request.form.get('cgpa', '')
        current_user.cgpa = float(cgpa) if cgpa else 0.0
        grad_year = request.form.get('graduation_year', '')
        current_user.graduation_year = int(grad_year) if grad_year else None
        current_user.skills = request.form.get('skills', '').strip()

        # Password change
        new_password = request.form.get('new_password', '')
        if new_password:
            current_user.password = generate_password_hash(new_password)

        # Resume upload
        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(f'resume_{current_user.id}_{file.filename}')
                filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                current_user.resume_filename = filename

        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('student.profile'))

    return render_template('student/profile.html', student=current_user)
