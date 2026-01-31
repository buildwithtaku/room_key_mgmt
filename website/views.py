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
    return render_template('dashboard.html',user=current_user, recent_logs=recent_logs)

@views.route('/return-keys', methods=['GET','POST'])
@login_required
def return_key():
    keys=Key.query.all()
    # Get all keys that are currently issued
    issued_keys = KeyLog.query.filter_by(action=KeyLog.KeyAction.ISSUED).all()
    # Get the most recent log for each key
    latest_issues = {}
    for log in issued_keys:
        if log.room_number not in latest_issues: #store only the latest issued key log
            latest_issues[log.room_number] = log
        elif log.timestamp > latest_issues[log.room_number].timestamp: #show only the latest issued key log
            latest_issues[log.room_number] = log
    
    # Handle return form submission
    if request.method == 'POST':
        room_number = request.form.get('room_number', '')
        
        if room_number in latest_issues:
            #students that share a key together
            student_email = Student.query.filter_by(room_number=room_number).all()
            for student in student_email:
                send_key_return_notification(student, room_number)
            
            log_to_return = latest_issues[room_number]
            
            # Create a return log
            return_log = KeyLog(
                key_id=log_to_return.key_id,
                student_id=log_to_return.student_id,
                duty_session_id=log_to_return.duty_session_id,
                action=KeyLog.KeyAction.RETURNED,
                timestamp=datetime.utcnow(),
            )
            db.session.add(return_log)
            db.session.commit()
            
            flash(f'Key for room {room_number} has been returned.', category='success')
            return redirect(url_for('views.return_key'))
        else:
            flash(f'No issued key found for room {room_number}.', category='error')
            return redirect(url_for('views.return_key'))
        
    issued_rooms = [log.room_number for log in latest_issues.values()]
    return render_template("return_keys.html", 
                         user=current_user, 
                         issued_rooms=issued_rooms,
                         issued_keys=latest_issues.values(), keys=keys)

def send_key_return_notification(student, room_number):
    msg = Message(
        'Key Return Notification',
        sender='noreply@yourdomain.com',
        recipients=[student.email]
    )
    msg.body = f'''
    Dear {student.fname} {student.lname},

    The key for room {room_number} that had been checked out has been returned by another roommate of yours.

    Best regards,
    Key Management System
    '''
    mail.send(msg)
    
    
@views.route('/generate-qr')
@login_required
def generate_qr():
    return render_template('generate_qr.html', user=current_user)
    