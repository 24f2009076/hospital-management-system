from app import app
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash

db = SQLAlchemy(app)



from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()




class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=True)
    phone_no = db.Column(db.String(15), unique=True, nullable=True)
    role = db.Column(db.String(50), nullable=False)  # 'admin'|'doctor'|'patient'

    doctor_profile = db.relationship('Doctor', uselist=False, back_populates='user', cascade='all, delete-orphan', passive_deletes=True, single_parent=True)


class Department(db.Model):
    __tablename__ = 'departments'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)


class Doctor(db.Model):
    __tablename__ = 'doctors'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    dept_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete="CASCADE"), nullable=False)
    bio = db.Column(db.Text, nullable=True)

    user = db.relationship('User', back_populates='doctor_profile')
    department = db.relationship('Department', backref=db.backref('doctors', cascade="all, delete-orphan", passive_deletes=True))


class Patient(db.Model):
    __tablename__ = 'patients'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete="CASCADE"), nullable=False)
    gender = db.Column(db.String(10), nullable=True)

    user = db.relationship('User', backref=db.backref('patient_profile', uselist=False, cascade="all, delete-orphan", passive_deletes=True))


class DoctorAvailability(db.Model):
    __tablename__ = 'doctor_availabilities'
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete="CASCADE"), nullable=False)
    available_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)

    doctor = db.relationship('Doctor', backref=db.backref('availabilities', cascade="all, delete-orphan", passive_deletes=True))


class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete="CASCADE"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete="CASCADE"), nullable=False)
    appointment_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="upcoming")       # upcoming | cancelled | completed

    patient = db.relationship('Patient', backref=db.backref('appointments', cascade="all, delete-orphan", passive_deletes=True))
    doctor = db.relationship('Doctor', backref=db.backref('appointments', cascade="all, delete-orphan", passive_deletes=True))


class Treatment(db.Model):
    __tablename__ = 'treatments'
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id', ondelete="CASCADE"), nullable=False)
    diagnosis = db.Column(db.Text, nullable=False)
    prescription = db.Column(db.Text, nullable=False)
    treat = db.Column(db.Text, nullable=True)

    appointment = db.relationship('Appointment', backref=db.backref('treatment', uselist=False, cascade="all, delete-orphan", passive_deletes=True))


with app.app_context():
    db.create_all()

    admin = User.query.filter_by(role='admin').first()

    if not admin:
        admin_user = User(
            username='admin',
            password_hash=generate_password_hash('admin'),
            name='Administrator',
            role='admin'
        )
        db.session.add(admin_user)
        db.session.commit()