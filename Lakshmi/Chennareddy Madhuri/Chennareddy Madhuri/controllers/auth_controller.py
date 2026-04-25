from flask import render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from models.user_model import db, Student

class AuthController:
    
    def login(self):
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            
            student = Student.query.filter_by(username=username).first()
            
            if student and student.check_password(password):
                login_user(student)
                session['user_id'] = student.id
                session['username'] = student.username
                flash('Logged in successfully!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password', 'error')
        
        return render_template('login.html')
    
    def register(self):
        if request.method == 'POST':
            username = request.form.get('username')
            email = request.form.get('email')
            password = request.form.get('password')
            full_name = request.form.get('full_name')
            department = request.form.get('department')
            year = request.form.get('year')
            interests = request.form.get('interests')
            
            if Student.query.filter_by(username=username).first():
                flash('Username already exists', 'error')
                return redirect(url_for('register'))
            
            if Student.query.filter_by(email=email).first():
                flash('Email already registered', 'error')
                return redirect(url_for('register'))
            
            student = Student(
                username=username,
                email=email,
                full_name=full_name,
                department=department,
                year=year,
                interests=interests
            )
            student.set_password(password)
            
            db.session.add(student)
            db.session.commit()
            
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        
        return render_template('register.html')
    
    def logout(self):
        logout_user()
        session.clear()
        flash('Logged out successfully', 'info')
        return redirect(url_for('index'))