<<<<<<< HEAD
# placement-portal-application
=======
# PlacementCell — Institute Placement Portal

A full-featured placement portal built with Flask, Jinja2, SQLite, and plain CSS (no Bootstrap).

## Tech Stack
- **Backend**: Flask
- **Frontend**: Jinja2 templating, HTML, custom CSS
- **Database**: SQLite (via Flask-SQLAlchemy)
- **Auth**: Flask-Login

---

## Setup Instructions

### 1. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the application
```bash
python app.py
```

The app will start at: **http://127.0.0.1:5000**

The SQLite database (`placement.db`) is created automatically on first run.

---

## Default Admin Credentials
| Field    | Value                   |
|----------|-------------------------|
| Email    | admin@placement.edu     |
| Password | admin123                |

> Admin pre-exists in the database. No registration is needed/allowed for admin.

---

## User Roles & Flow

### Admin
- Login at /login → select "Admin"
- Approve/reject company registrations
- Approve/reject placement drives
- Manage all students and companies (search, blacklist, delete)
- View all applications and placement history

### Company
1. Register at /register/company
2. Wait for admin approval
3. Login at /login → select "Company"
4. Create placement drives (sent for admin approval)
5. View applicants and update their status

### Student
1. Register at /register/student
2. Login at /login → select "Student"
3. Browse and apply to approved drives
4. Track application status and history
5. Upload resume and manage profile

---

## Key Features
- Role-based login (Admin / Company / Student)
- Admin approval workflow for companies and drives
- Duplicate application prevention
- Application status tracking (Applied → Shortlisted → Selected/Rejected)
- Resume upload
- Student/Company blacklisting
- Search students by name, ID, email, or phone
- Complete placement history per student
- Responsive layout with clean CSS (no Bootstrap)
>>>>>>> 108f77b (finish)
