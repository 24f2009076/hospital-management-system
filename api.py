from app import app
from flask import url_for, request, session, jsonify
from models import User, Patient, Doctor, Department, DoctorAvailability, Appointment, Treatment, db
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, date, timedelta

# PATIENT CRUD

# get all patients
@app.route('/api/patients', methods=['GET'])
def get_patients_api():
    patients = Patient.query.all()
    patients_data = [{
        'id': patient.id,
        'name': patient.user.name,
        'username': patient.user.username,
        'gender': patient.gender,
        'phone_no': patient.user.phone_no,
        'email': patient.user.email
    } for patient in patients]

    return jsonify(patients_data)


# get a single patient using patient_id
@app.route('/api/patient/<int:patient_id>', methods=['GET'])
def get_patient_api(patient_id):
    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({'error': "Patient not found"}), 404
    

    patient_data = {
        'id': patient.id,
        'name': patient.user.name,
        'username': patient.user.username,
        'gender': patient.gender,
        'phone_no': patient.user.phone_no,
        'email': patient.user.email
    }
    return jsonify(patient_data)


# Create new patient
@app.route('/api/patient/add', methods=['POST'])
def add_patient_api():
    data = request.get_json()

    required_fields = ['username', 'name', 'password', 'gender']
    if not all(field in data for field in required_fields):
        return jsonify({'error': "Missing required fields"}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': "Username already exists"}), 409
    
    if data.get('phone_no'):
        if User.query.filter_by(phone_no=data.get('phone_no')).first():
            return jsonify({'error': "Phone number already exists"}), 409
        
    if data.get('email'):
        if User.query.filter_by(email=data.get('email')).first():
            return jsonify({'error': "Email already exists"}), 409
    
    new_user = User(
        name=data['name'],
        username=data['username'],
        password_hash=generate_password_hash(data['password']),
        email=data['email'],
        phone_no=data['phone_no'],
        role="patient"
    )

    db.session.add(new_user)
    db.session.flush()

    new_patient = Patient(
        user_id=new_user.id,
        gender=data['gender'],
    )

    db.session.add(new_patient)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
    
    return jsonify({
        'message': "Patient created successfully",
        'user_id': new_user.id,
        'patien_id': new_patient.id
    }), 201


# Update a patient
@app.route('/api/patient/<int:patient_id>/update', methods=['PUT'])
def update_patient_api(patient_id):

    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({'error': "Patient not found"}), 404
    user = patient.user
    
    data = request.get_json()
    if not data:
        return jsonify({'error': "No data recieved"}), 400
    
    if 'username' in data:
        if User.query.filter(User.username==data['username'], User.id!=user.id).first():
            return jsonify({'error': "Username already exists"}), 409
        user.username = data['username']
    
    if 'name' in data:
        user.name = data['name']

    if 'password' in data:
        user.password_hash = generate_password_hash(data['password'])

    if 'email' in data:
        if User.query.filter(User.email == data['email'], User.id != user.id).first():
            return jsonify({'error': "Email already exists"}), 409
        user.email = data['email']
    
    if 'phone_no' in data:
        if User.query.filter(User.phone_no == data['phone_no'], User.id != user.id).first():
            return jsonify({'error': "Phone number already exists"}), 409
        user.phone_no = data['phone_no']
    
    if 'gender' in data:
        patient.gender = data['gender']

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
    
    return jsonify({
        'message': "Patient successfully updated",
        'user_id': user.id,
        'patient_id': patient.id
    }), 200


# Delete a patient
@app.route('/api/patient/<int:patient_id>/delete', methods=['DELETE'])
def delete_patient_api(patient_id):

    patient = Patient.query.get(patient_id)
    if not patient:
        return jsonify({'error': "Patient not found"}), 404

    try:
        db.session.delete(patient.user)
        db.session.commit()
    except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500
    
    return jsonify({
        'message': "Patient successfully deleted",
    }), 200



# DOCTOR CRUD

# get all doctors
@app.route('/api/doctors', methods=['GET'])
def get_doctors_api():
    doctors = Doctor.query.all()

    doctors_data = [{
        'id': doctor.id,
        'name': doctor.user.name,
        'username': doctor.user.username,
        'department': doctor.department.name,
        'phone_no': doctor.user.phone_no,
        'email': doctor.user.email,
        'bio': doctor.bio
    } for doctor in doctors]

    return jsonify(doctors_data)


# get a single doctor using doctor_id
@app.route('/api/doctor/<int:doctor_id>', methods=['GET'])
def get_doctor_api(doctor_id):
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({'error': "Doctor not found"}), 404
    

    doctor_data = {
        'id': doctor.id,
        'name': doctor.user.name,
        'username': doctor.user.username,
        'department': doctor.department.name,
        'phone_no': doctor.user.phone_no,
        'email': doctor.user.email,
        'bio': doctor.bio
    }
    return jsonify(doctor_data)


# Create new doctor
@app.route('/api/doctor/add', methods=['POST'])
def add_doctor_api():
    data = request.get_json()

    required_fields = ['username', 'name', 'password', 'department']

    if not all(field in data for field in required_fields):
        return jsonify({'error': "Missing required fields"}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': "Username already exists"}), 409
    
    if not Department.query.filter_by(name=data['department']).first():
        return jsonify({'error': "Department doesn't exist"}), 404
    department = Department.query.filter_by(name=data['department']).first()

    if data.get('phone_no'):
        if User.query.filter_by(phone_no=data.get('phone_no')).first():
            return jsonify({'error': "Phone number already exists"}), 409
        
    if data.get('email'):
        if User.query.filter_by(email=data.get('email')).first():
            return jsonify({'error': "Email already exists"}), 409
    
    new_user = User(
        name=data['name'],
        username=data['username'],
        password_hash=generate_password_hash(data['password']),
        email=data.get('email'),
        phone_no=data.get('phone_no'),
        role="doctor"
    )

    db.session.add(new_user)
    db.session.flush()

    new_doctor = Doctor(
        user_id=new_user.id,
        dept_id=department.id,
        bio=data.get('bio')
    )

    db.session.add(new_doctor)

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
    
    return jsonify({
        'message': "Doctor created successfully",
        'user_id': new_user.id,
        'doctor_id': new_doctor.id
    }), 201


# Update new doctor
@app.route('/api/doctor/<int:doctor_id>/update', methods=['PUT'])
def update_doctor_api(doctor_id):
    data = request.get_json()
    if not data:
        return jsonify({'error': "No data recieved"}), 400
    
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({'error': "Doctor not found"}), 404
    user = doctor.user

    if 'username' in data:
        if User.query.filter(User.username==data['username'], User.id!=user.id).first():
            return jsonify({'error': "Username already exists"}), 409
        user.username = data['username']
    
    if 'name' in data:
        user.name = data['name']

    if 'password' in data:
        user.password_hash = generate_password_hash(data['password'])

    if 'email' in data:
        if User.query.filter(User.email == data['email'], User.id != user.id).first():
            return jsonify({'error': "Email already exists"}), 409
        user.email = data['email']
    
    if 'phone_no' in data:
        if User.query.filter(User.phone_no == data['phone_no'], User.id != user.id).first():
            return jsonify({'error': "Phone number already exists"}), 409
        user.phone_no = data['phone_no']
    
    if 'department' in data:
        if not Department.query.filter_by(name=data['department']).first():
            return jsonify({'error': "Department doesn't exist"}), 404
        department = Department.query.filter_by(name=data['department']).first()
        doctor.dept_id = department.id
    
    if 'bio' in data:
        doctor.bio = data['bio']

    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
    
    return jsonify({
        'message': "Doctor updated successfully",
        'user_id': user.id,
        'doctor_id': doctor.id
    }), 200


# Delete a doctor
@app.route('/api/doctor/<int:doctor_id>/delete', methods=['DELETE'])
def delete_doctor_api(doctor_id):

    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return jsonify({'error': "Doctor not found"}), 404

    try:
        db.session.delete(doctor.user)
        db.session.commit()
    except Exception as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 500
    
    return jsonify({
        'message': "Doctor successfully deleted",
    }), 200



# Show all appointments
@app.route('/api/appointments', methods=['GET'])
def get_appointments_api():
    appointments = Appointment.query.all()

    appointment_data = [{
        "id": appointment.id,
        "doctor name": appointment.doctor.user.name,
        "patient name": appointment.patient.user.name,
        "date": appointment.appointment_date.strftime('%d %b, %Y'),
        "start time": appointment.start_time.strftime('%H:%M'),
        "end time": appointment.end_time.strftime('%H:%M'),
        "status": appointment.status
    } for appointment in appointments]

    return jsonify(appointment_data)