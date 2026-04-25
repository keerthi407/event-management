from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class Student(UserMixin, db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100))
    department = db.Column(db.String(50))
    year = db.Column(db.String(20))
    interests = db.Column(db.Text)
    points = db.Column(db.Integer, default=0)
    badge = db.Column(db.String(20), default='beginner')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    timetable = db.relationship('Timetable', backref='student', lazy=True, cascade='all, delete-orphan')
    registrations = db.relationship('Registration', backref='student', lazy=True, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='student', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash password using werkzeug's generate_password_hash"""
        self.password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    
    def check_password(self, password):
        """Verify password against hash"""
        if not self.password_hash:
            return False
        try:
            return check_password_hash(self.password_hash, password)
        except ValueError as e:
            print(f"Password check error: {e}")
            return False
    
    def add_points(self, points):
        self.points += points
        self.update_badge()
    
    def update_badge(self):
        if self.points >= 350:
            self.badge = 'platinum'
        elif self.points >= 200:
            self.badge = 'gold'
        elif self.points >= 100:
            self.badge = 'silver'
        elif self.points >= 50:
            self.badge = 'bronze'
        else:
            self.badge = 'beginner'
    
    def get_interests_list(self):
        if self.interests:
            return [interest.strip() for interest in self.interests.split(',')]
        return []
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'department': self.department,
            'year': self.year,
            'points': self.points,
            'badge': self.badge,
            'interests': self.get_interests_list()
        }