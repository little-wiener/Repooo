from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import Company, PlacementDrive, Application, Student
from datetime import datetime, date

company_bp = Blueprint('company', __name__)


def company_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'company':
            flash('Company access required.', 'error')
            return redirect(url_for('auth.login'))
        if current_user.approval_status != 'Approved':
            flash('Your account is not yet approved.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@company_bp.route('/dashboard')
@login_required
@company_required
def dashboard():
    drives = PlacementDrive.query.filter_by(company_id=current_user.id).all()
    drive_stats = []
    for drive in drives:
        app_count = Application.query.filter_by(drive_id=drive.id).count()
        shortlisted = Application.query.filter_by(drive_id=drive.id, status='Shortlisted').count()
        selected = Application.query.filter_by(drive_id=drive.id, status='Selected').count()
        drive_stats.append({'drive': drive, 'total': app_count, 'shortlisted': shortlisted, 'selected': selected})
    return render_template('company/dashboard.html', drive_stats=drive_stats, company=current_user)


@company_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@company_required
def profile():
    if request.method == 'POST':
        current_user.hr_contact = request.form.get('hr_contact', '').strip()
        current_user.hr_phone = request.form.get('hr_phone', '').strip()
        current_user.website = request.form.get('website', '').strip()
        current_user.industry = request.form.get('industry', '').strip()
        current_user.description = request.form.get('description', '').strip()
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('company.profile'))
    return render_template('company/profile.html', company=current_user)


@company_bp.route('/drives')
@login_required
@company_required
def drives():
    drives = PlacementDrive.query.filter_by(company_id=current_user.id).order_by(PlacementDrive.created_at.desc()).all()
    return render_template('company/drives.html', drives=drives)


@company_bp.route('/drives/create', methods=['GET', 'POST'])
@login_required
@company_required
def create_drive():
    if request.method == 'POST':
        job_title = request.form.get('job_title', '').strip()
        job_description = request.form.get('job_description', '').strip()
        eligibility = request.form.get('eligibility_criteria', '').strip()
        package = request.form.get('package_lpa', '')
        location = request.form.get('location', '').strip()
        job_type = request.form.get('job_type', 'Full-Time')
        deadline_str = request.form.get('application_deadline', '')

        if not all([job_title, job_description, deadline_str]):
            flash('Please fill all required fields.', 'error')
            return render_template('company/create_drive.html')

        try:
            deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
            if deadline <= date.today():
                flash('Deadline must be a future date.', 'error')
                return render_template('company/create_drive.html')

            drive = PlacementDrive(
                company_id=current_user.id,
                job_title=job_title,
                job_description=job_description,
                eligibility_criteria=eligibility,
                package_lpa=float(package) if package else None,
                location=location,
                job_type=job_type,
                application_deadline=deadline,
                status='Pending'
            )
            db.session.add(drive)
            db.session.commit()
            flash('Placement drive submitted for admin approval.', 'success')
            return redirect(url_for('company.drives'))
        except Exception as e:
            db.session.rollback()
            flash('Error creating drive. Please try again.', 'error')

    return render_template('company/create_drive.html')


@company_bp.route('/drives/<int:drive_id>/edit', methods=['GET', 'POST'])
@login_required
@company_required
def edit_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.company_id != current_user.id:
        flash('Unauthorized.', 'error')
        return redirect(url_for('company.drives'))

    if request.method == 'POST':
        drive.job_title = request.form.get('job_title', '').strip()
        drive.job_description = request.form.get('job_description', '').strip()
        drive.eligibility_criteria = request.form.get('eligibility_criteria', '').strip()
        package = request.form.get('package_lpa', '')
        drive.package_lpa = float(package) if package else None
        drive.location = request.form.get('location', '').strip()
        drive.job_type = request.form.get('job_type', 'Full-Time')
        deadline_str = request.form.get('application_deadline', '')
        if deadline_str:
            drive.application_deadline = datetime.strptime(deadline_str, '%Y-%m-%d').date()
        drive.status = 'Pending'  # reset for re-approval
        db.session.commit()
        flash('Drive updated and sent for re-approval.', 'success')
        return redirect(url_for('company.drives'))

    return render_template('company/edit_drive.html', drive=drive)


@company_bp.route('/drives/<int:drive_id>/delete', methods=['POST'])
@login_required
@company_required
def delete_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.company_id != current_user.id:
        flash('Unauthorized.', 'error')
        return redirect(url_for('company.drives'))
    Application.query.filter_by(drive_id=drive_id).delete()
    db.session.delete(drive)
    db.session.commit()
    flash('Drive deleted.', 'info')
    return redirect(url_for('company.drives'))


@company_bp.route('/drives/<int:drive_id>/close', methods=['POST'])
@login_required
@company_required
def close_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.company_id != current_user.id:
        flash('Unauthorized.', 'error')
        return redirect(url_for('company.drives'))
    drive.status = 'Closed'
    db.session.commit()
    flash('Drive closed.', 'info')
    return redirect(url_for('company.drives'))


@company_bp.route('/drives/<int:drive_id>/applications')
@login_required
@company_required
def drive_applications(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if drive.company_id != current_user.id:
        flash('Unauthorized.', 'error')
        return redirect(url_for('company.drives'))
    applications = Application.query.filter_by(drive_id=drive_id).all()
    return render_template('company/applications.html', drive=drive, applications=applications)


@company_bp.route('/applications/<int:app_id>/update', methods=['POST'])
@login_required
@company_required
def update_application(app_id):
    application = Application.query.get_or_404(app_id)
    drive = PlacementDrive.query.get(application.drive_id)
    if drive.company_id != current_user.id:
        flash('Unauthorized.', 'error')
        return redirect(url_for('company.drives'))
    new_status = request.form.get('status')
    notes = request.form.get('notes', '')
    if new_status in ['Applied', 'Shortlisted', 'Selected', 'Rejected']:
        application.status = new_status
        application.notes = notes
        db.session.commit()
        flash('Application status updated.', 'success')
    return redirect(url_for('company.drive_applications', drive_id=drive.id))
