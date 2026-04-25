# add_users.py - Run this in your Flask app context
from app import app, db
from models.user_model import Student

students_data = [
    {"username": "sri_sai", "full_name": "Sri Sai Durga", "email": "sri.sai@campus.edu", "department": "CSE", "year": "3rd Year"},
    {"username": "nandini_r", "full_name": "Nandini Reddy", "email": "nandini@campus.edu", "department": "ECE", "year": "2nd Year"},
    {"username": "sravani_k", "full_name": "Sravani Kamineni", "email": "sravani@campus.edu", "department": "IT", "year": "3rd Year"},
    {"username": "vyshnavi_y", "full_name": "Vyshnavi Yarlagadda", "email": "vyshnavi@campus.edu", "department": "CSE", "year": "4th Year"},
    {"username": "bhavana_a", "full_name": "Bhavana Akkineni", "email": "bhavana@campus.edu", "department": "Mech", "year": "2nd Year"},
    {"username": "sindhu_k", "full_name": "Sindhu Karumanchi", "email": "sindhu@campus.edu", "department": "CSE", "year": "1st Year"},
    {"username": "deepthi_k", "full_name": "Deepthi Konidela", "email": "deepthi@campus.edu", "department": "ECE", "year": "3rd Year"},
    {"username": "lasya_n", "full_name": "Lasya Nallamothu", "email": "lasya@campus.edu", "department": "IT", "year": "2nd Year"},
    {"username": "anusha_p", "full_name": "Anusha Pasupuleti", "email": "anusha@campus.edu", "department": "CSE", "year": "3rd Year"},
    {"username": "sahithi_g", "full_name": "Sahithi Gunturu", "email": "sahithi@campus.edu", "department": "ECE", "year": "4th Year"}
]

with app.app_context():
    for student_data in students_data:
        existing = Student.query.filter_by(username=student_data["username"]).first()
        if not existing:
            student = Student(
                username=student_data["username"],
                email=student_data["email"],
                full_name=student_data["full_name"],
                department=student_data["department"],
                year=student_data["year"],
                interests="technology, workshops, cultural events",
                points=0,
                badge="beginner"
            )
            student.set_password("password123")
            db.session.add(student)
            print(f"✅ Added: {student_data['full_name']}")
    
    db.session.commit()
    print(f"🎉 Added {len(students_data)} users successfully!")