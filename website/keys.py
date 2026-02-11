from flask import Blueprint, jsonify, request, flash, redirect, url_for, render_template
from .models import Key, KeyLog, Student, db, DutySession
from flask_login import login_required, current_user
from flask_mail import Message
from datetime import datetime
from . import mail

keys = Blueprint('keys', __name__)

@keys.route('/scan', methods=['POST'])
@login_required
def scan_qr():
    """
    Handles QR code scanning for key check-in/check-out.
    Accepts JSON with 'qr_data' containing student ID.
    """
    # Validate request content type
    if not request.is_json: 
        return jsonify({'status': 'error', 'message': 'Content-Type must be application/json'}), 400
    
    # Extract QR data
    data = request.get_json()
    qr_data = data.get('qr_data')
    
    # Validate QR data presence
    if not qr_data:
        return jsonify({'status': 'error', 'message': 'No QR data provided'}), 400
    
    # Validate QR data format (must be integer student ID)
    try:
        student_id = int(qr_data)
    except (ValueError, TypeError):
        return jsonify({'status': 'error', 'message': 'Invalid student ID format. Must be numeric.'}), 400
    
    print(f"[SCAN] Processing student ID: {student_id}")

    # Verify student exists
    student = Student.query.filter_by(student_id=student_id).first()
    if not student:
        return jsonify({
            'status': 'error',
            'message': f'Student with ID {student_id} not found in system'
        }), 404

    # Verify active duty session
    duty_session = DutySession.query.filter_by(
        staff_id=current_user.id, 
        end_time=None
    ).order_by(DutySession.start_time.desc()).first() # type: ignore

    if not duty_session:
        return jsonify({
            'status': 'error',
            'message': 'No active duty session. Please start a duty session first.'
        }), 400

    # Find key for student's room
    key = Key.query.filter_by(room_number=student.room_number).first()
    if not key:
        return jsonify({
            'status': 'error',
            'message': f'No key found for room {student.room_number}'
        }), 404

    # Get last action for this key
    last_log = KeyLog.query.filter_by(
        key_id=key.id
    ).order_by(KeyLog.timestamp.desc()).first() # type: ignore

    # CASE 1: Key is available (returned or never issued)
    if not last_log or last_log.action == KeyLog.KeyAction.RETURNED:
        
        message = f'Key for room {key.room_number} issued to {student.fname} {student.lname}'
        print(f"[SCAN] {message}")
        
        # Notify roommates
        try:
            send_key_issued_notification(student, key.room_number)
        except Exception as e:
            print(f"[WARNING] Failed to send notification: {str(e)}")
        
        # Create issuance log
        new_log = KeyLog(
            key_id=key.id, 
            student_id=student.student_id, 
            duty_session_id=duty_session.id, 
            room_number=key.room_number,
            action=KeyLog.KeyAction.ISSUED, 
            timestamp=datetime.utcnow()
        )
        db.session.add(new_log)
        db.session.commit()
        
        flash(message, category='success')
        return jsonify({
            'status': 'success',
            'message': message,
            'action': 'ISSUED',
            'room_number': key.room_number,
            'student_name': f'{student.fname} {student.lname}',
            'timestamp': datetime.utcnow().isoformat()
        }), 200
        
    # CASE 2: Key is already issued
    else:
        current_holder = last_log.student
        message = f'Key for room {key.room_number} is already issued to {current_holder.fname} {current_holder.lname}'
        print(f"[SCAN] {message}")
        
        # Notify current holder that someone wants the key
        try:
            send_key_wanted_notification(student, key.room_number)
        except Exception as e:
            print(f"[WARNING] Failed to send notification: {str(e)}")
        
        flash(message, category='error')
        return jsonify({
            'status': 'error',
            'message': message,
            'action': 'ALREADY_ISSUED',
            'room_number': key.room_number,
            'current_holder': f'{current_holder.fname} {current_holder.lname}',
            'requesting_student': f'{student.fname} {student.lname}',
            'timestamp': datetime.utcnow().isoformat()
        }), 400
    

def send_key_wanted_notification(requesting_student, room_number):
    """
    Notify current key holder that someone else wants the key.
    """
    last_issue_log = KeyLog.query.filter_by(
        action=KeyLog.KeyAction.ISSUED,
        room_number=room_number
    ).order_by(KeyLog.timestamp.desc()).first() # type: ignore
    
    if not last_issue_log or not last_issue_log.student:
        print(f"[WARNING] No issuance record found for room {room_number}")
        return None

    try:
        msg = Message(
            'Key Return Request',
            sender='noreply@yourdomain.com',
            recipients=[last_issue_log.student.email]
        )
        msg.body = f'''Dear {last_issue_log.student.fname} {last_issue_log.student.lname},

The key for room {room_number} that you currently have checked out is needed by {requesting_student.fname} {requesting_student.lname}.

Please return it to the front desk as soon as possible.

Best regards,
Key Management System
'''
        mail.send(msg)
        print(f"[EMAIL] Sent key wanted notification to {last_issue_log.student.email}")
    except Exception as e:
        print(f"[ERROR] Failed to send email: {str(e)}")
        raise
  
  
def send_key_issued_notification(student, room_number):
    """
    Notify roommates when a key is checked out.
    """
    roommates = Student.query.filter(
        Student.room_number == room_number, 
        Student.student_id != student.student_id
    ).all()
    
    if not roommates:
        print(f"[INFO] No roommates found for room {room_number}")
        return
    
    for mate in roommates:
        try:
            msg = Message(
                'Room Key Checked Out',
                sender='noreply@yourdomain.com',
                recipients=[mate.email]
            )
            msg.body = f'''Dear {mate.fname} {mate.lname},

The key for room {room_number} has been checked out by {student.fname} {student.lname}.

Best regards,
Key Management System
'''
            mail.send(msg)
            print(f"[EMAIL] Sent key issued notification to {mate.email}")
        except Exception as e:
            print(f"[ERROR] Failed to send email to {mate.email}: {str(e)}")