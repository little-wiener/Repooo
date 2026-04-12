from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import Admin, Student, Company, PlacementDrive, Application

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_students = Student.query.filter_by(is_blacklisted=False).count()
    total_companies = Company.query.filter_by(approval_status='Approved', is_blacklisted=False).count()
    total_drives = PlacementDrive.query.count()
    total_applications = Application.query.count()
    pending_companies = Company.query.filter_by(approval_status='Pending').count()
    pending_drives = PlacementDrive.query.filter_by(status='Pending').count()
    selected_count = Application.query.filter_by(status='Selected').count()

    recent_applications = Application.query.order_by(Application.application_date.desc()).limit(5).all()

    return render_template('admin/dashboard.html',
        total_students=total_students,
        total_companies=total_companies,
        total_drives=total_drives,
        total_applications=total_applications,
        pending_companies=pending_companies,
        pending_drives=pending_drives,
        selected_count=selected_count,
        recent_applications=recent_applications
    )


# --- Companies ---
@admin_bp.route('/companies')
@login_required
@admin_required
def companies():
    search = request.args.get('search', '').strip()
    query = Company.query
    if search:
        query = query.filter(
            (Company.company_name.ilike(f'%{search}%')) |
            (Company.id.cast(db.String).ilike(f'%{search}%'))
        )
    companies = query.order_by(Company.created_at.desc()).all()
    return render_template('admin/companies.html', companies=companies, search=search)


@admin_bp.route('/companies/<int:company_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.approval_status = 'Approved'
    db.session.commit()
    flash(f'{company.company_name} approved successfully.', 'success')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.is_rejected = not company.is_rejected
    company.approval_status = 'Rejected' if company.is_rejected else 'Pending'
    db.session.commit()
    if company.is_rejected:
        flash(f'{company.company_name} registration rejected.', 'info')
    else:
        flash(f'{company.company_name} registration revoked.', 'info')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>/blacklist', methods=['POST'])
@login_required
@admin_required
def blacklist_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.is_blacklisted = not company.is_blacklisted
    db.session.commit()
    status = 'blacklisted' if company.is_blacklisted else 'unblacklisted'
    flash(f'{company.company_name} has been {status}.', 'info')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_company(company_id):
    company = Company.query.get_or_404(company_id)
    # Delete associated drives and applications
    for drive in company.drives:
        Application.query.filter_by(drive_id=drive.id).delete()
    PlacementDrive.query.filter_by(company_id=company_id).delete()
    db.session.delete(company)
    db.session.commit()
    flash('Company deleted successfully.', 'info')
    return redirect(url_for('admin.companies'))


@admin_bp.route('/companies/<int:company_id>')
@login_required
@admin_required
def view_company(company_id):
    company = Company.query.get_or_404(company_id)
    return render_template('admin/view_company.html', company=company)


# --- Students ---
@admin_bp.route('/students')
@login_required
@admin_required
def students():
    search = request.args.get('search', '').strip()
    query = Student.query
    if search:
        query = query.filter(
            (Student.full_name.ilike(f'%{search}%')) |
            (Student.student_id.ilike(f'%{search}%')) |
            (Student.email.ilike(f'%{search}%')) |
            (Student.phone.ilike(f'%{search}%'))
        )
    students = query.order_by(Student.created_at.desc()).all()
    return render_template('admin/students.html', students=students, search=search)


@admin_bp.route('/students/<int:student_id>/blacklist', methods=['POST'])
@login_required
@admin_required
def blacklist_student(student_id):
    student = Student.query.get_or_404(student_id)
    student.is_blacklisted = not student.is_blacklisted
    db.session.commit()
    status = 'blacklisted' if student.is_blacklisted else 'unblacklisted'
    flash(f'{student.full_name} has been {status}.', 'info')
    return redirect(url_for('admin.students'))


@admin_bp.route('/students/<int:student_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    Application.query.filter_by(student_id=student_id).delete()
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted successfully.', 'info')
    return redirect(url_for('admin.students'))


@admin_bp.route('/students/<int:student_id>')
@login_required
@admin_required
def view_student(student_id):
    student = Student.query.get_or_404(student_id)
    applications = Application.query.filter_by(student_id=student_id).order_by(Application.application_date.desc()).all()
    return render_template('admin/view_student.html', student=student, applications=applications)


# --- Placement Drives ---
@admin_bp.route('/drives')
@login_required
@admin_required
def drives():
    status_filter = request.args.get('status', '')
    query = PlacementDrive.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    drives = query.order_by(PlacementDrive.created_at.desc()).all()
    return render_template('admin/drives.html', drives=drives, status_filter=status_filter)


@admin_bp.route('/drives/<int:drive_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'Approved'
    db.session.commit()
    flash('Placement drive approved.', 'success')
    return redirect(url_for('admin.drives'))


@admin_bp.route('/drives/<int:drive_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    drive.status = 'Rejected'
    db.session.commit()
    flash('Placement drive rejected.', 'info')
    return redirect(url_for('admin.drives'))


@admin_bp.route('/drives/<int:drive_id>')
@login_required
@admin_required
def view_drive(drive_id):
    drive = PlacementDrive.query.get_or_404(drive_id)
    applications = Application.query.filter_by(drive_id=drive_id).all()
    return render_template('admin/view_drive.html', drive=drive, applications=applications)


# --- Applications ---
@admin_bp.route('/applications')
@login_required
@admin_required
def applications():
    applications = Application.query.order_by(Application.application_date.desc()).all()
    return render_template('admin/applications.html', applications=applications)
