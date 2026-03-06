from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from .models import KeyLog, Key, Student
from flask_mail import Message
from datetime import datetime
from . import db, mail

views = Blueprint('views', __name__)

@views.route('/')
@login_required
def home():
    recent_logs = KeyLog.query.order_by(KeyLog.timestamp.desc()).limit(5).all() # type: ignore
    keys = Key.query.all() # type: ignore
    return render_template('home.html', user=current_user, recent_logs=recent_logs, keys=keys)

@views.route('/dashboard')
@login_required
def dashboard():
    #Get page number from URL (?page=1)
    page = request.args.get('page', 1, type=int)
    per_page = 20 # Number of logs to show per page
    # Get paginated logs, 50 per page
    pagination = KeyLog.query.order_by(KeyLog.timestamp.desc()).paginate(page=page, per_page=per_page, error_out=False) # type: ignore
    return render_template('dashboard.html', user=current_user, recent_logs=pagination.items, pagination=pagination)

@views.route('/return-keys', methods=['GET', 'POST'])
@login_required
def return_key():
    # Handle return form submission
    if request.method == 'POST':
        room_number = request.form.get('room_number', '')
        
        if not room_number:
            flash('No room selected.', category='error')
            return redirect(url_for('views.return_key'))
        
        # Get the most recent log for this room
        last_log = KeyLog.query.filter_by(
            room_number=room_number
        ).order_by(KeyLog.timestamp.desc()).first() # type: ignore
        
        # Check if key is actually issued
        if not last_log or last_log.action == KeyLog.KeyAction.RETURNED:
            flash(f'Key for room {room_number} is not currently issued.', category='error')
            return redirect(url_for('views.return_key'))
        
        # Get current duty session
        from .models import DutySession
        duty_session = DutySession.query.filter_by(
            staff_id=current_user.id,
            end_time=None
        ).order_by(DutySession.start_time.desc()).first() # type: ignore
        
        if not duty_session:
            flash('No active duty session. Please logout and login again.', category='error')
            return redirect(url_for('views.return_key'))
        
        # Notify students that key was returned
        try:
            students = Student.query.filter_by(room_number=room_number).all()
            for student in students:
                if student.email:
                    send_key_return_notification(student, room_number)
        except Exception as e:
            print(f"Email error: {e}")
        
        # Create return log
        return_log = KeyLog(
            key_id=last_log.key_id,
            student_id=last_log.student_id,
            duty_session_id=duty_session.id,
            room_number=room_number,
            action=KeyLog.KeyAction.RETURNED,
            timestamp=datetime.utcnow()
        )
        db.session.add(return_log)
        db.session.commit()
        
        flash(f'Key for room {room_number} has been returned.', category='success')
        return redirect(url_for('views.return_key'))
    
    # GET request - show issued keys
    # Get all issued keys that haven't been returned yet
    all_logs = KeyLog.query.order_by(KeyLog.timestamp.desc()).all()# type: ignore
    
    # Build a dict of room_number -> most recent log
    latest_logs = {}
    for log in all_logs:
        if log.room_number not in latest_logs:
            latest_logs[log.room_number] = log
    
    # Filter to only show rooms where last action was ISSUED
    issued_logs = [
        log for log in latest_logs.values() 
        if log.action == KeyLog.KeyAction.ISSUED
    ]
    
    return render_template(
        "return_keys.html",
        user=current_user,
        issued_keys=issued_logs,
        keys=Key.query.all() # type: ignore
    )

def send_key_return_notification(student, room_number):
    """Send email notification when key is returned"""
    try:
        msg = Message(
            'Key Return Notification',
            sender='noreply@yourdomain.com',
            recipients=[student.email]
        )
        msg.body = f'''Dear {student.fname} {student.lname},

The key for room {room_number} that had been checked out has been returned.

Best regards,
Key Management System
'''
        mail.send(msg)
    except Exception as e:
        print(f"Failed to send email to {student.email}: {e}")

@views.route('/generate-qr')
@login_required
def generate_qr():
    return render_template('generate_qr.html', user=current_user)

@views.route('/create-student', methods=['GET', 'POST'])
@login_required
def create_student():
    if request.method == 'POST':
        # Get form data
        student_id = request.form.get('student_id', '')
        fname = request.form.get('fname', '').strip()
        lname = request.form.get('lname', '').strip()
        room_number = request.form.get('room_number', '').strip()
        email = request.form.get('email', '').strip() or None
        
        # Validate required fields
        if not all([student_id, fname, lname, room_number]):
            flash('All required fields must be filled.', category='error')
            return redirect(url_for('views.create_student'))
        
        # Validate student_id is a valid integer
        try:
            student_id = int(student_id)
        except ValueError:
            flash('Student ID must be a valid number.', category='error')
            return redirect(url_for('views.create_student'))
        
        # Check if student already exists
        existing_student = Student.query.filter_by(student_id=student_id).first()
        if existing_student:
            flash(f'Student with ID {student_id} already exists.', category='error')
            return redirect(url_for('views.create_student'))
        
        # Validate field lengths
        if len(fname) > 30:
            flash('First name must be 30 characters or less.', category='error')
            return redirect(url_for('views.create_student'))
        
        if len(lname) > 30:
            flash('Last name must be 30 characters or less.', category='error')
            return redirect(url_for('views.create_student'))
        
        if len(room_number) > 3:
            flash('Room number must be 3 characters or less.', category='error')
            return redirect(url_for('views.create_student'))
        
        if email and len(email) > 254:
            flash('Email must be 254 characters or less.', category='error')
            return redirect(url_for('views.create_student'))
        
        # Validate email format if provided
        if email and '@' not in email:
            flash('Please enter a valid email address.', category='error')
            return redirect(url_for('views.create_student'))
        
        # Create new student
        try:
            new_student = Student(
                student_id=student_id,
                fname=fname,
                lname=lname,
                room_number=room_number,
                email=email
            )
            db.session.add(new_student)
            db.session.commit()
            flash(f'Student {fname} {lname} (ID: {student_id}) created successfully!', category='success')
            return redirect(url_for('views.create_student'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating student: {str(e)}', category='error')
            return redirect(url_for('views.create_student'))
    
    # GET request - show form
    return render_template('create_student.html', user=current_user)