from app import app
from flask import render_template, url_for, redirect, request, session
from models import User, Patient, Doctor, Department, DoctorAvailability, Appointment, Treatment, db
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, date, timedelta
import api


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
        patient_id = user.patient_profile.id
        return redirect(url_for('patient_dashboard_profile', patient_id=patient_id))
    elif role == 'doctor':
        doctor_id = user.doctor_profile.id
        return redirect(url_for('doctor_dashboard_appointments', doctor_id=doctor_id))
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

    search = request.args.get('dept_search')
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

    patients = Patient.query.all()
    return render_template("/dashboard/patient.html", patients=patients)


@app.route('/admin_dashboard/patients/<int:patient_id>/delete', methods=["GET", "POST"])
@auth_required
@admin_required
def delete_patient(patient_id):
    patient = Patient.query.get(patient_id)

    if not patient:
        return redirect(url_for('error', error_message="Patient not found."))

    if request.method == 'POST':
        try:
            db.session.delete(patient.user)
            db.session.commit()
        except Exception as e:
                db.session.rollback()
                return redirect(url_for('error', error_message="Database error: " + str(e)))
        
        return redirect(url_for('admin_dashboard_patients'))
    
    return render_template("dashboard/delete_patient.html", patient=patient)




@app.route('/admin_dashboard/patients/<int:patient_id>/history')
@auth_required
@admin_required
def show_history_admin(patient_id):
    patient = Patient.query.get(patient_id)
    appointments = Appointment.query.filter_by(
        patient_id=patient_id,
        status='completed'
    ).all()

    return render_template('/dashboard/patient_history.html', appointments=appointments, patient=patient)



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
    upcoming_appointments = Appointment.query.filter_by(doctor_id=doctor_id, status='upcoming').all()
    completed_appointments = Appointment.query.filter_by(doctor_id=doctor_id, status='completed').all()

    if not doctor:
        return redirect(url_for('error', error_message="Doctor not found."))
    
    return render_template("dashboard/show_doctor.html", doctor=doctor, upcoming_appointments=upcoming_appointments, completed_appointments=completed_appointments)



@app.route('/department/doctor/<int:appointment_id>/appointment')
@auth_required
@admin_required
def show_appointment_admin(appointment_id):
    appointment = Appointment.query.get(appointment_id)
    doctor = Doctor.query.get(appointment.doctor_id)
    patient = Patient.query.get(appointment.patient_id)

    return render_template("/dashboard/show_appointment_admin.html", appointment=appointment, doctor=doctor, patient=patient)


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


@app.route('/admin_dashboard/appointments')
@auth_required
@admin_required
def admin_dashboard_appointments():

    upcoming_appointments = Appointment.query.filter_by(status='upcoming').all()
    cancelled_appointments = Appointment.query.filter_by(status='cancelled').all()
    completed_appointments = Appointment.query.filter_by(status='completed').all()
    return render_template("/dashboard/appointment.html", upcoming_appointments=upcoming_appointments, cancelled_appointments=cancelled_appointments,completed_appointments=completed_appointments)






@app.route('/doctor_dashboard/<int:doctor_id>/profile')
@auth_required
@doctor_required
def doctor_dashboard_profile(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    return render_template("/dashboard/doctor/profile.html", doctor=doctor)



@app.route('/doctor_dashboard/<int:doctor_id>/appointments')
@auth_required
@doctor_required
def doctor_dashboard_appointments(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    upcoming_appointments = Appointment.query.filter(Appointment.doctor_id==doctor_id, Appointment.status=='upcoming').all()
    completed_appointments = Appointment.query.filter(Appointment.doctor_id==doctor_id, Appointment.status=='completed').all()
    cancelled_appointments = Appointment.query.filter(Appointment.doctor_id==doctor_id, Appointment.status=='cancelled').all()
    return render_template("/dashboard/doctor/appointments.html", doctor=doctor, upcoming_appointments=upcoming_appointments, completed_appointments=completed_appointments, cancelled_appointments=cancelled_appointments)


@app.route('/doctor_dashboard/appointments/<int:appointment_id>/show')
@auth_required
@doctor_required
def show_appointment(appointment_id):
    appointment = Appointment.query.get(appointment_id)
    doctor = Doctor.query.get(appointment.doctor_id)
    patient = Patient.query.get(appointment.patient_id)

    return render_template("/dashboard/doctor/show_appointment.html", appointment=appointment, doctor=doctor, patient=patient)


@app.route('/doctor_dashboard/appointments/<int:appointment_id>/treatment/add', methods=['POST'])
@auth_required
@doctor_required
def add_treatment(appointment_id):
    diagnosis = request.form.get('diagnosis')
    treat = request.form.get('treatment')
    prescription = request.form.get('prescription')

    if not diagnosis or not prescription:
        return redirect(url_for('error', error_message="Please fill out all the fields"))
    
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return redirect(url_for('error', error_message="Appointment not found"))
    
    new_treatment = Treatment(
        appointment_id=appointment_id,
        diagnosis=diagnosis,
        prescription=prescription,
        treat=treat
    )

    appointment.status = 'completed'

    try:
        db.session.add(new_treatment)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return redirect(url_for('error', error_message="Databse error " + str(e)))
    
    return redirect(url_for('doctor_dashboard_appointments', doctor_id=appointment.doctor_id))


@app.route('/doctor_dashboard/appointments/<int:appointment_id>/cancel', methods=['POST'])
@auth_required
def cancel_appointment(appointment_id):
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return redirect(url_for('error', error_message="Appointment not found"))
    
    doctor = appointment.doctor

    if appointment.status != 'upcoming':
        return redirect(url_for('error', error_message="Can't cancel a completed/cancelled appointment"))
    
    if request.method == "POST":
        appointment.status = 'cancelled'

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error " + str(e)))
    
    if session['role'] == 'doctor':
        return redirect(url_for('doctor_dashboard_appointments', doctor_id=doctor.id))
    elif session['role'] == 'patient':
        patient=Patient.query.filter(Patient.user_id==session['user_id']).first()
        return redirect(url_for('patient_dashboard_appointments', patient_id=patient.id))
    elif session['role'] == 'admin':
        return redirect(url_for('admin_dashboard_appointments'))


@app.route('/doctor_dashboard/appointments/<int:patient_id>/history')
@auth_required
@doctor_required
def show_history(patient_id):
    patient = Patient.query.get(patient_id)
    doctor = Doctor.query.filter_by(user_id=session['user_id']).first()
    appointments = Appointment.query.filter_by(
        patient_id=patient_id,
        status='completed'
    ).all()

    return render_template('/dashboard/doctor/patient_history.html', appointments=appointments, patient=patient, doctor=doctor)



@app.route('/doctor_dashboard/<int:doctor_id>/availability')
@auth_required
@doctor_required
def doctor_dashboard_availability(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    availability = DoctorAvailability.query.filter(DoctorAvailability.doctor_id==doctor_id).all()
    return render_template("/dashboard/doctor/availability.html", doctor=doctor, availability=availability)


@app.route('/doctor_dashboard/<int:doctor_id>/availability/add', methods=['GET', 'POST'])
@auth_required
@doctor_required
def add_availability(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    availability = DoctorAvailability.query.filter(DoctorAvailability.doctor_id==doctor_id).all()
    today = date.today()
    max_date = today + timedelta(days=7)

    if request.method == "POST":

        av_date = request.form.get('date')
        start_time = request.form.get('start')
        end_time = request.form.get('end')

        date_obj = datetime.strptime(av_date, "%Y-%m-%d").date()
        start_obj = datetime.strptime(start_time, "%H:%M").time()
        end_obj = datetime.strptime(end_time, "%H:%M").time()


        if start_obj >= end_obj:
            return redirect(url_for("error", error_message="End time must be after start time"))
        
        if not (today <= date_obj <= max_date):
            return redirect(url_for("error", error_message="Availability allowed for the next 7 days only"))
        
        overlap = DoctorAvailability.query.filter(
            DoctorAvailability.doctor_id==doctor_id,
            DoctorAvailability.available_date==date_obj,
            DoctorAvailability.start_time<end_obj,
            DoctorAvailability.end_time>start_obj
        ).first()

        if overlap:
            return redirect(url_for("error", error_message="Time overlaps existing slot"))
        
        new_slot = DoctorAvailability(
            doctor_id=doctor_id,
            available_date=date_obj,
            start_time=start_obj,
            end_time=end_obj
        )
        
        try:
            db.session.add(new_slot)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for("error", error_message="Databse error " + str(e)))
        
        return redirect(url_for("doctor_dashboard_availability", doctor_id=doctor_id))

    return render_template("/dashboard/doctor/add_availability.html", doctor=doctor, availability=availability, today=today, max_date=max_date)



@app.route('/doctor_dashboard/availability/<int:slot_id>/delete', methods=['POST'])
@auth_required
@doctor_required
def delete_availability(slot_id):
    availability = DoctorAvailability.query.get(slot_id)
    if not availability:
        return redirect(url_for('error', error_message="Slot not found"))
    

    doctor = availability.doctor
    if request.method == "POST":
        
        appointments = Appointment.query.filter(
            Appointment.doctor_id == availability.doctor_id,
            Appointment.appointment_date == availability.available_date,
            Appointment.start_time < availability.end_time,
            Appointment.end_time > availability.start_time
        ).all()

        for appointment in appointments:
            db.session.delete(appointment)

        db.session.delete(availability)

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error " + str(e)))
        
    return redirect(url_for('doctor_dashboard_availability', doctor_id=doctor.id))









@app.route('/patient_dashboard/<int:patient_id>/profile', methods=['GET', 'POST'])
@auth_required
def patient_dashboard_profile(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return redirect('error', error_message="Patient not found")
    
    user = User.query.filter(User.id==patient.user_id).first()
    if not user:
        return redirect('error', error_message="User not found")
    
    if request.method == 'POST':
        username = request.form.get('username')
        name = request.form.get('name')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        email = request.form.get('email') or None
        phone_no = request.form.get('phone_no') or None
        gender = request.form.get('gender')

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
        
        if patient.gender != gender:
            patient.gender = gender

        if user.name != name:
            user.name=name
            session['name'] = name

        

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error: " + str(e)))
            
        return redirect(url_for('patient_dashboard'))
    

    return render_template('/dashboard/patient/edit_profile.html', patient=patient)





@app.route('/patient_dashboard/<int:patient_id>/appointments', methods=['GET', 'POST'])
@auth_required
def patient_dashboard_appointments(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return redirect(url_for('error', error_message="Patient not found"))
    
    upcoming_appointments = Appointment.query.filter(Appointment.patient_id==patient_id, Appointment.status=='upcoming').all()
    
    return render_template('/dashboard/patient/appointments.html', patient=patient, upcoming_appointments=upcoming_appointments)


@app.route('/patient_dashboard/<int:patient_id>/past_appointments')
@auth_required
def patient_dashboard_past_appointments(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return redirect(url_for('error', error_message="Patient not found"))
    
    completed_appointments = Appointment.query.filter(Appointment.patient_id==patient_id, Appointment.status=='completed').all()
    
    return render_template('/dashboard/patient/past_appointments.html', patient=patient, completed_appointments=completed_appointments)


@app.route('/patient_dashboard/appointments/<int:appointment_id>/show')
@auth_required
def show_appointment_patient(appointment_id):
    appointment = Appointment.query.get(appointment_id)
    doctor = Doctor.query.get(appointment.doctor_id)
    patient = Patient.query.get(appointment.patient_id)

    return render_template("/dashboard/patient/show_appointment.html", appointment=appointment, doctor=doctor, patient=patient)

@app.route('/patient_dashboard/<int:patient_id>/appointments/book')
@auth_required
def book_appointment(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return redirect(url_for('error', error_message="Patient not found"))
    
    dept_search = request.args.get('dept_search')
    doctor_search = request.args.get('doctor_search')
    
    depts = Department.query.all()

    doctors_query = Doctor.query.join(User)

    if dept_search and dept_search != 'all':
        doctors_query = doctors_query.filter(Doctor.dept_id == int(dept_search))

    if doctor_search:
        doctors_query = doctors_query.filter(User.name.ilike(f"%{doctor_search}%"))

    doctors = doctors_query.all()

    return render_template('/dashboard/patient/book_appointment.html', patient=patient, depts=depts, doctors=doctors)



@app.route('/patient_dashboard/<int:patient_id>/appointments/<int:doctor_id>/appoint', methods=['GET', 'POST'])
@auth_required
def appoint_doctor(patient_id, doctor_id):
    
    patient = Patient.query.get(patient_id)
    doctor = Doctor.query.get(doctor_id)
    availabilities = DoctorAvailability.query.filter_by(doctor_id=doctor_id).all()

    if not patient:
        return redirect(url_for('error', error_message="Patient not found"))
    if not doctor:
        return redirect(url_for('error', error_message="Doctor not found"))
    
    if request.method == 'POST':
        
        date_str = request.form.get('date')
        start = request.form.get('start') or None
        duration = (request.form.get('duration'))

        # print(date_str, start, duration)

        if not(date_str and start and duration):
            return redirect(url_for('error', error_message="Please fill out all the fields"))
        
        duration = int(duration)
        
        start_time = datetime.strptime(start, "%H:%M")
        end_time = start_time + timedelta(minutes=duration)
        appointment_date = datetime.strptime(date_str, "%Y-%m-%d").date()

        start_t = start_time.time()
        end_t = end_time.time()

        availability = DoctorAvailability.query.filter(
            DoctorAvailability.doctor_id==doctor_id,
            DoctorAvailability.available_date==appointment_date,
            DoctorAvailability.start_time<=start_t,
            DoctorAvailability.end_time>=end_t
        ).first()

        if not availability:
            return redirect(url_for('error', error_message="Selected time is out of bounds"))

        conflict = Appointment.query.filter(
            Appointment.doctor_id==doctor_id,
            Appointment.appointment_date==appointment_date,
            Appointment.start_time<end_t,
            Appointment.end_time>start_t,
            Appointment.status != 'cancelled'
        ).first()

        if conflict:
            return redirect(url_for('error', error_message="Sorry slot is already booked"))
        
        new_appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            start_time=start_t,
            end_time=end_t,
            status='upcoming'
        )

        try:
            db.session.add(new_appointment)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error " + str(e)))
        
        return redirect(url_for('patient_dashboard_appointments', patient_id=patient_id))
    
    return render_template('/dashboard/patient/appoint_doctor.html', doctor=doctor, patient=patient, availability=availabilities)


@app.route('/patient_dashboard/<int:patient_id>/appointments/<int:appointment_id>/reschedule', methods=['GET', 'POST'])
@auth_required
def reschedule_appointment(patient_id, appointment_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return redirect(url_for('error', error_message="Patient not found"))
    appointment = Appointment.query.get(appointment_id)
    if not appointment:
        return redirect(url_for('error', error_message="Appointment not found"))
    doctor_id = appointment.doctor_id
    available = DoctorAvailability.query.filter_by(
        doctor_id=doctor_id,
        available_date=appointment.appointment_date,
    ).first()


    if request.method == 'POST':
        start = request.form.get('start') or None
        duration = int(request.form.get('duration'))


        start_time = datetime.strptime(start, "%H:%M").time()
        start_dt = datetime.combine(appointment.appointment_date, start_time)
        end_dt = start_dt + timedelta(minutes=duration)
        end_time = end_dt.time()

        if not (available.start_time <= start_time <= available.end_time and
                available.start_time <= end_time <= available.end_time):
            return redirect(url_for('error', error_message="Selected time is out of bounds"))

        if(start_time != appointment.start_time or end_time != appointment.end_time):
            conflict = Appointment.query.filter(
                Appointment.id != appointment_id,
                Appointment.doctor_id==doctor_id,
                Appointment.appointment_date==appointment.appointment_date,
                Appointment.start_time<end_time,
                Appointment.end_time>start_time,
                Appointment.status != 'cancelled'
            ).first()

            if conflict:
                return redirect(url_for('error', error_message="Sorry slot is already booked!"))
        
        appointment.start_time = start_time
        appointment.end_time = end_time

        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return redirect(url_for('error', error_message="Database error " + str(e)))
        
        return redirect(url_for('patient_dashboard_appointments', patient_id=patient_id))
    

    return render_template('/dashboard/patient/reschedule.html', appointment=appointment,patient=patient, available=available)