# create_test_user.py
import sys
import os

# Add the current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models.user_model import Student
from werkzeug.security import generate_password_hash

def create_test_users():
    """Create test users with proper password hashes"""
    with app.app_context():
        try:
            # Clear existing users (optional - comment out if you want to keep existing)
            print("Clearing existing users...")
            Student.query.delete()
            
            # Create test users
            users = [
                {
                    'username': 'admin',
                    'email': 'admin@campus.edu',
                    'password': 'admin123',
                    'full_name': 'Admin User',
                    'department': 'Administration',
                    'year': 'Staff',
                    'interests': 'management,events',
                    'points': 100,
                    'badge': 'gold'
                },
                {
                    'username': 'john_doe',
                    'email': 'john@example.com',
                    'password': 'john123',
                    'full_name': 'John Doe',
                    'department': 'Computer Science',
                    'year': '3rd Year',
                    'interests': 'AI,programming,hackathons',
                    'points': 45,
                    'badge': 'bronze'
                },
                {
                    'username': 'jane_smith',
                    'email': 'jane@example.com',
                    'password': 'jane123',
                    'full_name': 'Jane Smith',
                    'department': 'Electronics',
                    'year': '2nd Year',
                    'interests': 'robotics,workshops',
                    'points': 85,
                    'badge': 'silver'
                },
                {
                    'username': 'testuser',
                    'email': 'test@example.com',
                    'password': 'test123',
                    'full_name': 'Test User',
                    'department': 'Computer Science',
                    'year': '1st Year',
                    'interests': 'coding,workshops,sports',
                    'points': 0,
                    'badge': 'beginner'
                }
            ]
            
            print("\nCreating test users...")
            for user_data in users:
                user = Student(
                    username=user_data['username'],
                    email=user_data['email'],
                    full_name=user_data['full_name'],
                    department=user_data['department'],
                    year=user_data['year'],
                    interests=user_data['interests'],
                    points=user_data['points'],
                    badge=user_data['badge']
                )
                # Set password with proper hashing
                user.set_password(user_data['password'])
                db.session.add(user)
                print(f"✓ Created user: {user_data['username']} (password: {user_data['password']})")
            
            # Commit all changes
            db.session.commit()
            print("\n" + "="*50)
            print("✅ Test users created successfully!")
            print("="*50)
            print("\n📋 LOGIN CREDENTIALS:")
            print("-"*30)
            for user_data in users:
                print(f"Username: {user_data['username']}")
                print(f"Password: {user_data['password']}")
                print("-"*30)
            
            # Count total users
            total_users = Student.query.count()
            print(f"\nTotal users in database: {total_users}")
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            db.session.rollback()
            print("\nIf you see a database error, make sure:")
            print("1. MySQL is running in XAMPP")
            print("2. Database 'campus_event_db' exists")
            print("3. Connection string in config.py is correct")

if __name__ == '__main__':
    print("="*50)
    print("🔧 SMART CAMPUS EVENT HUB - USER SETUP")
    print("="*50)
    create_test_users()
    print("\n🎉 Setup complete! You can now login with the credentials above.")