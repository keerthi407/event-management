# create_users.py
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models.user_model import Student
from werkzeug.security import generate_password_hash

def create_users():
    """Create test users with proper password hashes"""
    with app.app_context():
        try:
            # First, clear existing users if you want fresh start
            # Uncomment the line below if you want to delete all users
            # Student.query.delete()
            
            # Check if users already exist
            existing_count = Student.query.count()
            print(f"Existing users: {existing_count}")
            
            if existing_count > 0:
                print("\nCurrent users in database:")
                for user in Student.query.all():
                    print(f"  - ID: {user.id}, Username: {user.username}, Email: {user.email}")
                
                choice = input("\nDo you want to add more users? (y/n): ")
                if choice.lower() != 'y':
                    print("Exiting...")
                    return
            
            # Create new users
            print("\nCreating new users...")
            users_created = []
            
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
                    'interests': 'AI,Programming,Hackathons',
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
                    'interests': 'Robotics,Workshops',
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
                    'interests': 'Coding,Workshops,Sports',
                    'points': 0,
                    'badge': 'beginner'
                }
            ]
            
            for user_data in users:
                # Check if username already exists
                existing = Student.query.filter_by(username=user_data['username']).first()
                if existing:
                    print(f"  ⚠ User '{user_data['username']}' already exists, skipping...")
                    continue
                
                # Check if email already exists
                existing_email = Student.query.filter_by(email=user_data['email']).first()
                if existing_email:
                    print(f"  ⚠ Email '{user_data['email']}' already exists, skipping...")
                    continue
                
                # Create new user
                student = Student(
                    username=user_data['username'],
                    email=user_data['email'],
                    full_name=user_data['full_name'],
                    department=user_data['department'],
                    year=user_data['year'],
                    interests=user_data['interests'],
                    points=user_data['points'],
                    badge=user_data['badge']
                )
                student.set_password(user_data['password'])
                db.session.add(student)
                users_created.append(user_data)
                print(f"  ✓ Created: {user_data['username']} (password: {user_data['password']})")
            
            db.session.commit()
            
            print("\n" + "="*50)
            print("✅ USERS CREATED SUCCESSFULLY!")
            print("="*50)
            
            if users_created:
                print("\n📋 NEW LOGIN CREDENTIALS:")
                print("-"*30)
                for user in users_created:
                    print(f"Username: {user['username']}")
                    print(f"Password: {user['password']}")
                    print(f"Email: {user['email']}")
                    print("-"*30)
            
            # Show all users
            print("\n📋 ALL USERS IN DATABASE:")
            print("-"*50)
            for user in Student.query.all():
                print(f"ID: {user.id} | Username: {user.username} | Email: {user.email} | Badge: {user.badge}")
            
        except Exception as e:
            print(f"\n❌ Error: {e}")
            db.session.rollback()
            print("\nTroubleshooting:")
            print("1. Make sure MySQL is running")
            print("2. Check database connection in config.py")
            print("3. Verify all tables are created")

if __name__ == '__main__':
    print("="*50)
    print("🔧 SMART CAMPUS EVENT HUB - USER MANAGEMENT")
    print("="*50)
    create_users()