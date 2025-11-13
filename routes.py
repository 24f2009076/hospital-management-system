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


def doctor_required(func):
    @wraps(func)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if user.role != 'doctor':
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


@app.route('/admin_dashboard/profile', methods=['GET', 'POST'])
@auth_required
@admin_required
def admin_dashboard_profile():
    user_id = session.get('user_id')
    user = User.query.filter(User.id==user_id).first()
    username = user.username

    if request.method == 'POST':
        username = request.form.get('username')
        name = request.form.get('name')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        email = request.form.get('email') or None
        phone_no = request.form.get('phone_no') or None

        if not username or not name:
            return redirect(url_for('error', error_message="Please fill out all the fields."))
        
        if password:
            if password != confirm_password:
                return redirect(url_for('error', error_message="Passwords don't match."))
            user.password_hash = generate_password_hash(password)
        
        
        if username != user.username:
            existing_user = User.query.filter(User.username==username).first()
            if existing_user:
                return redirect(url_for('error', error_message="Username already exists"))
            user.username=username
        
        if email and email != user.email:
            existing_user = User.query.filter(User.email==email).first()
            if existing_user:
                return redirect(url_for('error', error_message="User with this email already exists"))
            user.email=email


        if phone_no and phone_no != user.phone_no:
            existing_user = User.query.filter(User.phone_no==phone_no).first()
            if existing_user:
                return redirect(url_for('error', error_message="Username with this phone number already exists"))
            user.phone_no=phone_no
        
        if user.name != name:
            user.name=name
            session['name'] = name
            
        user.role='admin'

        

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error: " + str(e)))
            
        return redirect(url_for('admin_dashboard_profile'))
    

    return render_template("/dashboard/admin.html", user=user)



@app.route('/admin_dashboard/doctors')
@auth_required
@admin_required
def admin_dashboard_doctors():

    search = request.args.get('search')
    if search:
        depts = Department.query.filter(Department.name.ilike(f"%{search}%")).all()
        return render_template("/dashboard/doctor.html", depts=depts)

    depts = Department.query.all()
    return render_template("/dashboard/doctor.html", depts=depts)


@app.route('/admin_dashboard/patients')
@auth_required
@admin_required
def admin_dashboard_patients():

    search = request.args.get('search')
    param = request.args.get('param')
    if search:
        if param == "name":
            patients = User.query.filter(User.role=='patient', User.name.ilike(f"%{search}%")).all()
        elif param == "id":
            patients = User.query.filter(User.role=='patient', User.id==search).all()
        elif param == "contact":
            patients = User.query.filter((User.role=='patient') & ( (User.email.ilike(f"%{search}%")) | (User.phone_no.ilike(f"%{search}%")))).all()
        return render_template("/dashboard/patient.html", patients=patients)

    patients = User.query.filter(User.role =='patient').all()
    return render_template("/dashboard/patient.html", patients=patients)


@app.route('/admin_dashboard/patients/<int:patient_id>/delete', methods=["GET", "POST"])
@auth_required
@admin_required
def delete_patient(patient_id):
    patient = User.query.filter_by(id=patient_id, role='patient').first()

    if not patient:
        return redirect(url_for('error', error_message="Patient not found."))

    if request.method == 'POST':
        try:
            db.session.delete(patient)
            db.session.commit()
        except Exception as e:
                db.session.rollback()
                return redirect(url_for('error', error_message="Database error: " + str(e)))
        
        return redirect(url_for('admin_dashboard_patients'))
    
    return render_template("dashboard/delete_patient.html", patient=patient)



@app.route('/admin_dashboard/appointments')
@auth_required
@admin_required
def admin_dashboard_appointments():
    appointments = Appointment.query.all()
    return render_template("/dashboard/appointment.html", appointments=appointments)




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
    search = request.args.get('search')

    if search:
        doctors = Doctor.query.join(User).filter(
            User.name.ilike(f"%{search}%")
    )
        return render_template("dashboard/show_department.html", dept=dept, doctors=doctors)

    doctors = Doctor.query.filter_by(dept_id=dept.id).all()
    
    return render_template("dashboard/show_department.html", dept=dept, doctors=doctors)



@app.route('/department/<int:dept_id>/edit', methods=['GET', 'POST'])
@auth_required
@admin_required
def edit_department(dept_id):
    dept = Department.query.filter_by(id=dept_id).first()
    if not dept:
        return redirect(url_for('error', error_message="Department not found."))

    if request.method == 'POST': 

        name = request.form.get('dept_name')
        description = request.form.get('dept_description')

        if not name:
            return redirect(url_for('error', error_message="Please fill out all the fields."))
        
        dept.name = name
        dept.description = description

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error: " + str(e)))
        
        return redirect(url_for('admin_dashboard_doctors'))
        
    return render_template("dashboard/edit_department.html", dept=dept)


@app.route('/department/<int:dept_id>/delete', methods=['GET','POST'])
@auth_required
@admin_required
def delete_department(dept_id):

    dept = Department.query.filter_by(id=dept_id).first()

    if not dept:
        return redirect(url_for('error', error_message="Department not found."))
    doctors = Doctor.query.filter_by(dept_id=dept_id).all()

    if(len(doctors) > 0):
        return redirect(url_for('error', error_message="Cannot delete department with assigned doctors."))
    
    if request.method == 'POST':
        try:
            db.session.delete(dept)
            db.session.commit()
        except Exception as e:
                db.session.rollback()
                return redirect(url_for('error', error_message="Database error: " + str(e)))
        
        return redirect(url_for('admin_dashboard_doctors'))
    
    return render_template("dashboard/delete_department.html", dept=dept)
    
    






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
    email = request.form.get('email') or None
    phn_no = request.form.get('phn_no') or None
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








@app.route('/department/doctor/<int:doctor_id>')
@auth_required
@admin_required
def show_doctor(doctor_id):
    doctor = Doctor.query.filter_by(id=doctor_id).first()

    if not doctor:
        return redirect(url_for('error', error_message="Doctor not found."))
    
    return render_template("dashboard/show_doctor.html", doctor=doctor)


@app.route('/department/doctor/<int:doctor_id>/add', methods=['GET', 'POST'])
@auth_required
@admin_required
def edit_doctor(doctor_id):
    doctor = Doctor.query.filter_by(id=doctor_id).first()

    if not doctor:
        return redirect(url_for('error', error_message="Doctor not found."))
    
    if request.method == 'POST':
        name = request.form.get('name')
        user_name = request.form.get('user_name')
        password = request.form.get('password')
        con_password = request.form.get('con_password')
        dept = request.form.get('dept')
        email = request.form.get('email')
        phn_no = request.form.get('phn_no')
        bio = request.form.get('bio')

        if not (name and user_name and dept):
            return redirect(url_for('error', error_message="Please fill out all the fields."))
        
        if password:
            
            if (password != con_password):
                return redirect(url_for('error', error_message="Passwords don't match."))
            
            password_hash = generate_password_hash(password)
        
        
        user = doctor.user
        user.name = name
        user.user_name = user_name
        user.password_hash = password_hash if password else user.password_hash
        doctor.dept_id = dept
        user.email = email
        user.phone_no = phn_no
        doctor.bio = bio

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error: " + str(e)))
        
        return redirect(url_for('show_doctor', doctor_id=doctor.id))
    
    return render_template("dashboard/edit_doctor.html", doctor=doctor, depts=Department.query.all())



@app.route('/department/doctor/<int:doctor_id>/delete', methods=['GET', 'POST'])
@auth_required
@admin_required
def delete_doctor(doctor_id):
    doctor = Doctor.query.filter_by(id=doctor_id).first()
    if not doctor:
        return redirect(url_for('error', error_message="Doctor not found."))


    dept_id = doctor.department.id


    if request.method == 'POST':

        try:
            db.session.delete(doctor.user)


            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error: " + str(e)))

        return redirect(url_for('show_department', dept_id=dept_id))

    return render_template("dashboard/delete_doctor.html", doctor=doctor)







@app.route('/doctor_dashboard/profile')
@auth_required
def doctor_dashboard_profile():
    return render_template("/dashboard/doctor_dashboard.html")

@app.route('/doctor_dashboard/appointments')
@auth_required
def doctor_dashboard_appointments():
    return render_template("/dashboard/doctor_dashboard.html")



@app.route('/patient_dashboard/profile')
@auth_required
def patient_dashboard_profile():
    return render_template("/dashboard/patient_dashboard.html")