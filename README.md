# Hospital Management System

A lightweight modular Hospital Management System built using Flask and SQLAlchemy, designed to manage doctors, patients, departments, appointments, and treatments efficiently.

<br>

## Features
- <b>Doctor Management</b>: Register, update and track doctors with departments and availability
- <b>Patient Management</b>: maintain patient details and appointment history
- <b>Appointments</b>: schedule, view and cancel doctor appointments dynamically
- <b>Doctor Availability</b>: store and display doctors' time slots for easy slot booking
- <b>Treatment</b>: maintain diagnosis, prescription and follow-up details
- <b>Authentication</b>: Designed to integrate with secure login (admin/patient/doctor) 


## Installation & Setup

### **1.Clone the repository**

git clone https://github.com/24f2009076/hospital-management-system.git
cd hospital-management-system

### **2.Create a .env file with the following variables**
FLASK_DEBUG=true
FLASK_APP=app.py
SQLALCHEMY_DATABASE_URI=sqlite:///db.sqlite3
SQLALCHEMY_TRACK_MODIFICATIONS=False
SECRET_KEY="super-secret-key"

### **3. Create and activate virtual environment**

python -m venv venv
source venv/bin/activate    # Linux & Mac<br>
venv/Scripts/activate       # Windows

### **4. Install dependencies**

pip install -r requirements.txt

### **5. Run the application**

flask run
This app will start at:     http://127.0.0.1:5000

---


## Technologies Used

- Flask  
- SQLAlchemy  
- SQLite  
- Bootstrap  
- Jinja2  
- Python 3.10+  

---

## Author

Pratyus Dutta 
