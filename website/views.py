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
    return render_template('home.html', user=current_user, recent_logs=recent_logs)

@views.route('/dashboard')
@login_required
def dashboard():
    recent_logs = KeyLog.query.order_by(KeyLog.timestamp.desc()).all() # type: ignore
    return render_template('dashboard.html', user=current_user, recent_logs=recent_logs)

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