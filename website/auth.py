from flask import Blueprint, render_template, request, flash, session, redirect, url_for
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from .models import Staff, DutySession
from datetime import datetime
from . import db

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('views.home'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        staff = Staff.query.filter_by(username=username).first()
        if staff and password:#This ensures password is never None
            if check_password_hash(staff.password_hash, password):
                login_user(staff, remember=True)
                # Start a new duty session
                new_session = DutySession(staff_id=staff.id)
                db.session.add(new_session)
                db.session.commit()
                flash('Logged in successfully!', category='success')
                return redirect(url_for('views.home'))
            else:
                flash('Incorrect password, try again.', category='error')
                return redirect(url_for('auth.login'))
        else:
            flash('Username does not exist.', category='error')
            return redirect(url_for('auth.login'))
    return render_template('login.html', user=current_user)

@auth.route('/logout')
@login_required
def logout():
    # End the current duty session
    current_session = DutySession.query.filter_by(staff_id=current_user.id, end_time=None).first()
    
    if current_session:
        current_session.end_time = datetime.utcnow()
        db.session.commit()
        
    logout_user()
    session.clear()
    
    response = redirect(url_for('auth.login'))
    response.delete_cookie('remember_token')
    response.delete_cookie('session')
    return response

@auth.route('/signup', methods=['GET','POST'])
def signup():
    if request.method=='POST':
        username = request.form.get('username', '')
        firstname = request.form.get('firstname', '')
        lastname = request.form.get('lastname', '')
        password = request.form.get('password', '')
        password1 = request.form.get('password1', '')
        
        staff = Staff.query.filter_by(username=username).first()
        
        if staff:
            flash('Username already exists', category='error')
        elif len(username)<2:
            flash('Username too short', category='error')
        elif  len(firstname)<2:
            flash('First name is too short', category='error')
        elif  password!=password1:
            flash('Passwords are not the same', category='error')
        elif  len(password)<7:
            flash('Password is too short', category='error')
        else:
            new_staff= Staff(
                fname = firstname,
                lname=lastname,
                username=username,
                password_hash=generate_password_hash(password)
            )
            db.session.add(new_staff)
            db.session.commit()
            login_user(new_staff, remember=True)
            flash('Account created!', category='success')
            return redirect(url_for('views.home'))
        
    return render_template('signup.html',user=current_user)