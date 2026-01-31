# website/keys.py

from flask import Blueprint, jsonify, request, flash, redirect, url_for
from .models import Key, KeyLog, Student, db, DutySession
from flask_login import login_required, current_user
from flask_mail import Message
from datetime import datetime
from . import mail

keys = Blueprint('keys', __name__)

@keys.route('/scan', methods=['POST'])
@login_required
def scan_qr():
    # Ensure the request contains JSON data
    if not request.is_json: 
        return jsonify({'error': 'Invalid input'}), 400
    
    #store the QR data that was scanned
    data = request.get_json()
    qr_data = int(data.get('qr_data'))
    
    # Validate QR data
    if not qr_data:
        return jsonify({'status': 'error', 'message': 'No QR data provided'}), 400
    
    try:
        qr_data = int(qr_data)
    except ValueError:
        return jsonify({'status': 'error', 'message': 'Invalid student ID format'}), 400
    
    print("SCAN HIT:", qr_data)

    # Assuming QR code contains student_id
    student = Student.query.filter_by(student_id=qr_data).first()
    if not student:
        return jsonify({'status':'error','message': 'Student not found'}), 404

    # Get the current active duty session
    duty_session = DutySession.query.filter_by(
        staff_id=current_user.id, 
        end_time=None
    ).order_by(DutySession.start_time.desc()).first() # type: ignore

    if not duty_session:
        return jsonify({'error': 'No active duty session'}), 400

    # Find the key for the student's room
    key = Key.query.filter_by(room_number=student.room_number).first()
    if not key:
        return jsonify({'status':'error','message': 'Key not found for this room'}), 404

    # Check the last action for this key
    last_log = KeyLog.query.filter_by(key_id=key.id).order_by(KeyLog.timestamp.desc()).first() # type: ignore

    # If key was returned, issue it.
    # If key was issued, notify the last student who took it.
    # If no log exists, issue the key.
    if not last_log or last_log.action == KeyLog.KeyAction.RETURNED:
        
        #tell the staff member that the key has been issued
        message = f'Key for room {key.room_number} has been issued to {student.fname} {student.lname}'
        
        # Notify other roommates when a key is taken
        send_key_issued_notification(student, key.room_number)
        
        # Create new key log for issuance
        new_log = KeyLog(key_id=key.id, 
                         student_id=student.student_id, 
                         duty_session_id=duty_session.id, 
                         action=KeyLog.KeyAction.ISSUED, 
                         timestamp=datetime.utcnow())
        db.session.add(new_log)
        db.session.commit()
        
        flash(message, category='success')
        return jsonify({
            'status': 'success',
            'message': message,
            'action': "ISSUED",
            'room_number': key.room_number,
            'student_name': f'{student.fname} {student.lname}',
            'timestamp': datetime.utcnow().isoformat()
        })
        
    else:
        # Key is already issued
        message= f'Key for room {key.room_number} is already issued and cannot be issued again.'
        
        # If , notify the last student who took it
        # if last_log.student_id != student.student_id:
        send_key_wanted_notification(last_log.student, key.room_number)
        
        # Flash message for staff interface
        flash(message, category='error')
        return jsonify({
            'status': 'error',
            'message': message,
            'action': 'ALREADY_ISSUED',  # ✅ Return string instead of Enum
            'room_number': key.room_number,
            'current_holder': f'{last_log.student.fname} {last_log.student.lname}',
            'timestamp': datetime.utcnow().isoformat()
        }), 400
    

def send_key_wanted_notification(student, room_number):
    #last student who issued the key
    last_issue_log  = KeyLog.query.filter_by(
        action=KeyLog.KeyAction.ISSUED,
        room_number = room_number
        ).order_by(KeyLog.timestamp.desc()).first() # type: ignore
    
    if not last_issue_log:
        return None  # No issuance found for this room

    msg = Message(
        'Key Wanted Notification',
        sender='noreply@yourdomain.com',
        recipients=[last_issue_log.student.email]
    )
    msg.body = f'''
    Dear {last_issue_log.student.fname} {last_issue_log.student.lname},

    The key for room {room_number} that you had checked out is been looked for by {student.fname} {student.lname}.
    Please return it as soon as possible.

    Best regards,
    Key Management System
    '''
    mail.send(msg)
  
  
def send_key_issued_notification(student, room_number):
    #notify other roommates when a key is taken
    student_id = student.student_id
    room_mates = Student.query.filter(
        Student.room_number == room_number, 
        Student.student_id != student_id
        ).all()
    
    for mate in room_mates:
        msg = Message(
            'Key Wanted Notification',
            sender='noreply@yourdomain.com',
            recipients=[mate.email]
        )
        msg.body = f'''
        Dear {mate.fname} {mate.lname},

        The key for room {room_number} has been taken by {student.fname, student.lname}.

        Best regards,
        Key Management System
        '''
        mail.send(msg)
        
# @keys.route('/key_logs')
# @login_required
# def key_logs():
#     logs = KeyLog.query.order_by(KeyLog.timestamp.desc()).all() # type: ignore
#     return jsonify([{
#         'id': log.id,
#         'room_number': log.room_number,
#         'student_name': f'{log.student.fname} {log.student.lname}',
#         'action': log.action,
#         'timestamp': log.timestamp.isoformat(),
#         'staff_name': f'{log.duty_session.staff.fname} {log.duty_session.staff.lname}'
#     } for log in logs])
    
    
# .desc() is showing errors and they are said the code is correct but the Pylance is raising an error so we ignored the error