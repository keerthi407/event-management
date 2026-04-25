# config.py
import os

class Config:
    SECRET_KEY = 'your-secret-key-here-change-in-production'
    
    # MySQL connection (no password)
   # config.py - SQLite (No password needed!)
class Config:
    SECRET_KEY = 'your-secret-key'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///campus_event.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # ... rest of your config
    
    # Application settings
    POINTS_PER_EVENT = 10
    BADGES = {
        'bronze': 50,
        'silver': 100,
        'gold': 200,
        'platinum': 350
    }
    
    EVENT_CATEGORIES = [
        'Workshop', 'Seminar', 'Hackathon', 'Cultural',
        'Technical', 'Sports', 'Internship', 'Placement',
        'Guest Lecture', 'Competition'
    ]
    
    DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']