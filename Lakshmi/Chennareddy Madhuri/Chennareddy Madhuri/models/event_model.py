from models.user_model import db
from datetime import datetime

class Event(db.Model):
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(50))
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time)
    location = db.Column(db.String(200))
    organizer = db.Column(db.String(100))
    capacity = db.Column(db.Integer)
    registered_count = db.Column(db.Integer, default=0)
    points_awarded = db.Column(db.Integer, default=10)
    created_by = db.Column(db.Integer, db.ForeignKey('students.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    registrations = db.relationship('Registration', backref='event', lazy=True, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='event', lazy=True)
    
    def is_full(self):
        return self.registered_count >= self.capacity if self.capacity else False
    
    def get_available_seats(self):
        return self.capacity - self.registered_count if self.capacity else float('inf')
    
    def get_datetime(self):
        return datetime.combine(self.date, self.time)
    
    def get_end_datetime(self):
        if self.end_time:
            return datetime.combine(self.date, self.end_time)
        return self.get_datetime()
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'category': self.category,
            'date': self.date.strftime('%Y-%m-%d'),
            'time': self.time.strftime('%H:%M'),
            'end_time': self.end_time.strftime('%H:%M') if self.end_time else None,
            'location': self.location,
            'organizer': self.organizer,
            'capacity': self.capacity,
            'registered_count': self.registered_count,
            'available_seats': self.get_available_seats(),
            'points': self.points_awarded
        }

class Registration(db.Model):
    __tablename__ = 'registrations'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    status = db.Column(db.String(20), default='registered')
    registration_date = db.Column(db.DateTime, default=datetime.utcnow)
    attended = db.Column(db.Boolean, default=False)
    points_awarded = db.Column(db.Boolean, default=False)
    
    __table_args__ = (db.UniqueConstraint('student_id', 'event_id', name='unique_registration'),)

class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'))
    message = db.Column(db.Text)
    type = db.Column(db.String(50))
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'message': self.message,
            'type': self.type,
            'is_read': self.is_read,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M'),
            'event_id': self.event_id
        }