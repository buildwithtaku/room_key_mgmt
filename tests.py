from website import create_app, db
from website.models import Student, Staff, Key
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    # Clear existing data (CAUTION: Only for testing!)
    db.drop_all()
    db.create_all()
    
    # Create test staff
    staff = Staff(
        fname='John',
        lname='Doe',
        username='admin',
        password_hash=generate_password_hash('password123')
    )
    db.session.add(staff)
    
    # Create test students
    students = [
        Student(student_id=250299, fname='Takudzwa', lname='Nyamangara', 
                room_number='J37', email='takudzwanyamangara0@gmail.com'),
        Student(student_id=250100, fname='Bob', lname='Johnson', 
                room_number='J37', email='takudzwanyamangara0@gmail.com'),
        Student(student_id=250114, fname='Charlie', lname='Brown', 
                room_number='J37', email='takudzwanyamangara0@gmail.com'),
    ]
    db.session.add_all(students)
    
    # Create test keys
    keys = [
        Key(room_number='J37'),
        Key(room_number='J15'),
        Key(room_number='J19'),
    ]
    db.session.add_all(keys)
    
    db.session.commit()
    print("✅ Test data created successfully!")
    print("Username: admin")
    print("Password: password123")
    print("Test Student IDs: 250299, 250100, 250114")