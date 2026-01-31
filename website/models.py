from sqlalchemy import Enum as SQLEnum
from flask_login import UserMixin
from datetime import datetime
from typing import Optional
from enum import Enum
from . import db
import enum



class Student(db.Model):
    __tablename__ = 'students'
    
    student_id = db.Column(db.Integer, primary_key=True)
    fname = db.Column(db.String(length=30), nullable=False)
    lname = db.Column(db.String(length=30), nullable=False)
    room_number = db.Column(db.String(length = 3), nullable = False)
    email = db.Column(db.String(length = 254), nullable = True)
    
    key_logs = db.relationship(
        'KeyLog',
        backref='student',
        lazy=True
    )
    
    def __init__(self, student_id: int, fname: str, lname: str, room_number: str, email: Optional[str] = None):
        self.student_id = student_id
        self.fname = fname
        self.lname = lname
        self.room_number = room_number
        self.email = email
      
class Key(db.Model):
    __tablename__ = 'keys'
    
    id = db.Column(db.Integer, primary_key = True)
    room_number = db.Column(db.String(length=3), unique=True, nullable=False)
    # available = db.Column(db.Boolean(), nullable=False , default=True)
    
    key_logs = db.relationship(
        'KeyLog',
        backref='key',
        lazy=True
    )
    
    def __init__(self, room_number: str):
        self.room_number = room_number
    
class Staff(db.Model,UserMixin):
    __tablename__ = 'staff'
    
    id = db.Column(db.Integer, primary_key = True)
    fname = db.Column(db.String(length=30), nullable = False)
    lname = db.Column(db.String(length=30), nullable = False)
    username = db.Column(db.String(length=30), nullable = False, unique=True)
    password_hash = db.Column(db.String(length=255), nullable = False)
     
    def __init__(self, fname: str, lname: str, username: str, password_hash: str):
        self.fname = fname
        self.lname = lname
        self.username = username
        self.password_hash = password_hash
     
    duty_sessions = db.relationship(
        'DutySession',
        backref='staff',
        lazy=True
    )
    
class DutySession(db.Model):
    __tablename__ = 'duty_session'
    
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('staff.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=True)
    
    def __init__(self, staff_id: int, start_time: Optional[datetime] = None, end_time: Optional[datetime] = None):
        self.staff_id = staff_id
        self.start_time = start_time or datetime.utcnow()
        self.end_time = end_time
    
    key_logs = db.relationship(
        'KeyLog',
        backref='duty_session',
        lazy=True
    )
    
class KeyLog(db.Model):
    __tablename__ = 'key_logs'
    
    class KeyAction(Enum):
        ISSUED = "ISSUED"
        RETURNED = "RETURNED"
    id = db.Column(db.Integer, primary_key=True)
    key_id = db.Column(db.Integer, db.ForeignKey('keys.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.student_id'), nullable=False)
    room_number = db.Column(db.String(length=3), nullable=False)    
    duty_session_id = db.Column(db.Integer, db.ForeignKey('duty_session.id'), nullable=False)
    action = db.Column(db.Enum(KeyAction), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow,nullable=False)
    
    def __init__(self, key_id: int, student_id: int, duty_session_id: int, 
                 action: 'KeyAction' = KeyAction.ISSUED, timestamp: Optional[datetime] = None):
        self.key_id = key_id
        self.student_id = student_id
        self.duty_session_id = duty_session_id
        self.action = action
        self.timestamp = timestamp or datetime.utcnow()
        
        key = Key.query.get(key_id)
        if key:
            self.room_number = key.room_number
        else:
            self.room_number = "UNKNOWN"
    