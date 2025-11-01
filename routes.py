from app import app
from flask import render_template, url_for, redirect, request, session
from models import User, Patient, Doctor, Department, DoctorAvailability, Appointment, Treatment, db
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps




def auth_required(func):
    @wraps(func)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        return func(*args, **kwargs)
    return inner



def admin_required(func):
    @wraps(func)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if user.role != 'admin':
            return redirect(url_for('login'))
        
        return func(*args, **kwargs)
    return inner




@app.route('/')
def index():
    return render_template("index.html")

@app.route('/error')
def error():
    error_message = request.args.get('error_message', 'An unknown error occured.')
    prev_page = request.referrer or url_for('index')
    return render_template("error.html", error_message=error_message, prev_page=prev_page)


@app.route('/login')
def login():
    return render_template("login.html")


@app.route('/login', methods=['POST'])
def login_post():
    username = request.form.get('username')
    password = request.form.get('password')
    role = request.form.get('role')

    if not username or not password:
        return redirect(url_for('error', error_message="Please fill out all the fields."))
    
    user = User.query.filter_by(username=username, role=role).first()
    if not user:
        return redirect(url_for('error', error_message="User doesn not exist"))
    
    password_hash = user.password_hash
    if not check_password_hash(password_hash, password):
        return redirect(url_for('error', error_message="Incorrect password"))
    
    session['user_id'] = user.id
    session['role'] = user.role
    session['name'] = user.name
    return redirect(url_for('dashboard'))




@app.route('/logout')
@auth_required
def logout():
    session.pop('user_id')
    session.pop('role')
    return redirect(url_for('index'))



@app.route('/signup')
def signup():
    return render_template("signup.html")


@app.route('/signup', methods=['POST'])
def signup_post():
    username = request.form.get('username')
    name = request.form.get('name')
    gender = request.form.get('gender')
    password = request.form.get('password')
    confirm_password = request.form.get('confirm_password')
    email = request.form.get('email') or None
    phone_no = request.form.get('phone_no') or None

    # print(username, password, confirm_password, gender, name, email, phone_no)

    if not username or not password or not confirm_password or not gender or not name:
        return redirect(url_for('error', error_message="Please fill out all the fields."))
    
    if password != confirm_password:
        return redirect(url_for('error', error_message="Passwords don't match."))


    user = User.query.filter_by(username=username).first()
    if user:
        return redirect(url_for('error', error_message="Username already exists."))
    
    password_hash = generate_password_hash(password)

    new_user = User(
        username=username,
        password_hash=password_hash,
        name=name,
        email=email,
        phone_no=phone_no,
        role='patient'
    )

    try:
        db.session.add(new_user)
        db.session.flush()

        new_patient = Patient(
            user_id=new_user.id,
            gender=gender
        )

        db.session.add(new_patient)
        db.session.commit()
    
    except Exception as e:
        db.session.rollback()
        return redirect(url_for('error', error_message="Database error: " + str(e)))
    
    return redirect(url_for('login'))
    

    

@app.route('/dashboard')
@auth_required
def dashboard():
    user_id = session.get('user_id')

    user = User.query.filter_by(id=user_id).first()
    if not user:
        return redirect(url_for('error', error_message="User not found."))
    
    role = user.role
    if role == 'patient':
        return redirect(url_for('patient_dashboard_profile'))
    elif role == 'doctor':
        return redirect(url_for('doctor_dashboard_profile'))
    elif role == 'admin':
        return redirect(url_for('admin_dashboard_profile'))
    else:
        return redirect(url_for('error', error_message="Invalid role"))


@app.route('/admin_dashboard/profile')
@auth_required
@admin_required
def admin_dashboard_profile():
    return render_template("/dashboard/admin.html")

@app.route('/admin_dashboard/doctors')
@auth_required
@admin_required
def admin_dashboard_doctors():
    depts = Department.query.all()
    return render_template("/dashboard/doctor.html", depts=depts)

@app.route('/admin_dashboard/patients')
@auth_required
@admin_required
def admin_dashboard_patients():
    return render_template("/dashboard/patient.html")

@app.route('/admin_dashboard/appointments')
@auth_required
@admin_required
def admin_dashboard_appointments():
    return render_template("/dashboard/appointment.html")




@app.route('/dashboard/departments/add')
@auth_required
@admin_required
def add_department():
    return render_template("/dashboard/add_department.html")

@app.route('/dashboard/departments/add', methods=['POST'])
@auth_required
@admin_required
def add_department_post():
    name = request.form.get('dept_name')
    description = request.form.get('dept_description')

    if not name:
        return redirect(url_for('error', error_message="Please fill out all the fields."))
    
    existing_dept = Department.query.filter_by(name=name).first()
    if existing_dept:
        return redirect(url_for('error', error_message="Department already exists."))
    
    new_dept = Department(
        name=name,
        description=description
    )

    try:
        db.session.add(new_dept)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return redirect(url_for('error', error_message="Database error: " + str(e)))
    
    return redirect(url_for('admin_dashboard_doctors'))


@app.route('/department/<int:dept_id>')
@auth_required
@admin_required
def show_department(dept_id):
    
    dept = Department.query.filter_by(id=dept_id).first()

    if not dept:
        return redirect(url_for('error', error_message="Department not found."))
    doctors = Doctor.query.filter_by(dept_id=dept.id).all()
    
    return render_template("dashboard/show_department.html", dept=dept, doctors=doctors)



@app.route('/department/<int:dept_id>/add')
@auth_required
@admin_required
def add_doctor(dept_id):
    depts = Department.query.all()
    return render_template("dashboard/add_doctor.html", dept_id=dept_id, depts=depts)


@app.route('/department/<int:dept_id>/add', methods=['POST'])
@auth_required
@admin_required
def add_doctor_post(dept_id):
    
    name = request.form.get('name')
    user_name = request.form.get('user_name')
    password = request.form.get('password')
    con_password = request.form.get('con_password')
    dept = request.form.get('dept')
    email = request.form.get('email')
    phn_no = request.form.get('phn_no')
    bio = request.form.get('bio')

    if not (name and user_name and password and con_password and dept):
        print(name, user_name, password, con_password, dept)
        return redirect(url_for('error', error_message="Please fill out all the fields."))
    
    if password != con_password:
        return redirect(url_for('error', error_message="Passwords don't match."))
    
    existing_user = User.query.filter_by(username=user_name, role='doctor').first()

    if existing_user:
        return redirect(url_for('error', error_message="Username already exists."))
    
    password_hash = generate_password_hash(password)

    new_user = User(
        username=user_name,
        password_hash=password_hash,
        name=name,
        email=email,
        phone_no=phn_no,
        role='doctor'
    )

    try:
        db.session.add(new_user)
        db.session.flush()

        new_doctor = Doctor(
            user_id=new_user.id,
            dept_id=dept,
            bio=bio
        )

        db.session.add(new_doctor)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return redirect(url_for('error', error_message="Database error: " + str(e)))
    
    return redirect(url_for('show_department', dept_id=dept_id))




@app.route('/doctor_dashboard/profile')
@auth_required
def doctor_dashboard_profile():
    return render_template("/dashboard/doctor_dashboard.html")


@app.route('/patient_dashboard/profile')
@auth_required
def patient_dashboard_profile():
    return render_template("/dashboard/patient.html")