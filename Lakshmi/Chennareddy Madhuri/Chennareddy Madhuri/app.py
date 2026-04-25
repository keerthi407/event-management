# app.py
from flask import Flask, render_template, session, redirect, url_for, jsonify, request, flash
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from flask_cors import CORS
import os
from datetime import datetime, timedelta

from config import Config
from models.user_model import db, Student
from controllers.auth_controller import AuthController
from controllers.event_controller import EventController
from controllers.recommendation_controller import RecommendationController
from controllers.chatbot_controller import ChatbotController
from models.event_model import Event, Notification, Registration
from models.timetable_model import Timetable

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
CORS(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Initialize controllers
auth_controller = AuthController()
event_controller = EventController()
recommendation_controller = RecommendationController()
chatbot_controller = ChatbotController()

@login_manager.user_loader
def load_user(user_id):
    return Student.query.get(int(user_id))

# ==================== PUBLIC ROUTES ====================

@app.route('/')
def index():
    """Home page - No login required"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please enter both username and password', 'error')
            return redirect(url_for('login'))
        
        try:
            student = Student.query.filter_by(username=username).first()
            
            if student and student.check_password(password):
                login_user(student)
                session['user_id'] = student.id
                session['username'] = student.username
                flash('Logged in successfully!', 'success')
                
                next_page = request.args.get('next')
                if next_page:
                    return redirect(next_page)
                return redirect(url_for('dashboard'))
            else:
                flash('Invalid username or password', 'error')
        except Exception as e:
            print(f"Login error: {e}")
            flash('An error occurred during login. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Register page"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        department = request.form.get('department')
        year = request.form.get('year')
        interests = request.form.get('interests')
        
        # Validate input
        if not username or not email or not password:
            flash('Username, email and password are required!', 'error')
            return redirect(url_for('register'))
        
        # Check if user exists
        if Student.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))
        
        if Student.query.filter_by(email=email).first():
            flash('Email already registered', 'error')
            return redirect(url_for('register'))
        
        try:
            # Create new student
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
        except Exception as e:
            db.session.rollback()
            flash(f'Registration error: {str(e)}', 'error')
            return redirect(url_for('register'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    """Logout route"""
    logout_user()
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('index'))

@app.route('/leaderboard')
def leaderboard():
    """Leaderboard - Public view"""
    from utils.gamification_service import GamificationService
    gamification = GamificationService()
    top_students = gamification.get_leaderboard(20)
    return render_template('leaderboard.html', students=top_students)

# ==================== PROTECTED ROUTES ====================

@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard - Login required"""
    # Get user's timetable
    timetable_entries = Timetable.query.filter_by(student_id=current_user.id).all()
    
    # Organize timetable by day
    days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    timetable_by_day = {}
    for day in days_order:
        day_entries = [entry for entry in timetable_entries if entry.day == day]
        if day_entries:
            timetable_by_day[day] = sorted(day_entries, key=lambda x: x.start_time)
    
    return render_template('dashboard.html', user=current_user, timetable=timetable_by_day, days_order=days_order)

@app.route('/events')
def events():
    """Events listing - Public view"""
    events_list = Event.query.filter(
        Event.date >= datetime.now().date()
    ).order_by(Event.date).all()
    return render_template('events.html', events=events_list)

@app.route('/event/<int:event_id>')
def event_detail(event_id):
    """Event detail - Public view"""
    event = Event.query.get_or_404(event_id)
    
    is_registered = False
    if current_user.is_authenticated:
        registration = Registration.query.filter_by(
            student_id=current_user.id,
            event_id=event_id
        ).first()
        is_registered = registration is not None
    
    return render_template('event_detail.html', event=event, is_registered=is_registered)

# app.py (add these routes after your existing routes)

@app.route('/my-registrations')
@login_required
def my_registrations():
    """Show user's registered events"""
    registrations = Registration.query.filter_by(
        student_id=current_user.id
    ).join(Event).order_by(Event.date).all()
    return render_template('my_registrations.html', registrations=registrations)


@app.route('/register-event/<int:event_id>')
@login_required
def register_event_route(event_id):
    """Register for an event"""
    event = Event.query.get_or_404(event_id)
    
    # Check if already registered
    existing = Registration.query.filter_by(
        student_id=current_user.id,
        event_id=event_id
    ).first()
    
    if existing:
        flash(f'You are already registered for "{event.title}"', 'warning')
        return redirect(url_for('event_detail', event_id=event_id))
    
    # Check capacity
    if event.registered_count >= event.capacity:
        flash(f'Sorry, "{event.title}" is full!', 'error')
        return redirect(url_for('event_detail', event_id=event_id))
    
    # Create registration
    registration = Registration(
        student_id=current_user.id,
        event_id=event_id,
        status='registered'
    )
    
    event.registered_count += 1
    
    # Award points to student
    current_user.points += event.points_awarded
    
    db.session.add(registration)
    db.session.commit()
    
    flash(f'✅ Successfully registered for "{event.title}"! You earned {event.points_awarded} points.', 'success')
    return redirect(url_for('my_registrations'))


@app.route('/cancel-registration/<int:event_id>')
@login_required
def cancel_registration_route(event_id):
    """Cancel event registration"""
    registration = Registration.query.filter_by(
        student_id=current_user.id,
        event_id=event_id
    ).first_or_404()
    
    event = registration.event
    
    # Remove points
    current_user.points -= event.points_awarded
    event.registered_count -= 1
    
    db.session.delete(registration)
    db.session.commit()
    
    flash(f'❌ You have canceled registration for "{event.title}". {event.points_awarded} points deducted.', 'info')
    return redirect(url_for('my_registrations'))


# Update the existing register_event function in event_controller
# Also update the URL pattern in events.html to use register_event_route

@app.route('/event/<int:event_id>/register')
@login_required
def register_event(event_id):
    """Register for event - Login required"""
    return event_controller.register_event(event_id)

@app.route('/event/<int:event_id>/cancel')
@login_required
def cancel_registration(event_id):
    """Cancel registration - Login required"""
    return event_controller.cancel_registration(event_id)

@app.route('/recommendations')
@login_required
def recommendations():
    """Recommendations - Login required"""
    return recommendation_controller.get_recommendations()

@app.route('/api/recommendations/timetable')
@login_required
def timetable_recommendations():
    """Timetable recommendations API"""
    return recommendation_controller.get_timetable_recommendations()

@app.route('/api/recommendations/interest')
@login_required
def interest_recommendations():
    """Interest recommendations API"""
    return recommendation_controller.get_interest_based()

@app.route('/chatbot')
@login_required
def chatbot():
    """Chatbot page"""
    return chatbot_controller.chat_page()

@app.route('/api/chatbot/send', methods=['POST'])
@login_required
def chatbot_send():
    """Chatbot API"""
    return chatbot_controller.send_message()

@app.route('/api/chatbot/suggestions')
@login_required
def chatbot_suggestions():
    """Chatbot suggestions API"""
    return chatbot_controller.get_suggestions()

@app.route('/upload-timetable', methods=['GET', 'POST'])
@login_required
def upload_timetable():
    """Upload timetable"""
    if request.method == 'POST':
        if 'timetable_file' not in request.files:
            flash('No file selected', 'error')
            return redirect(url_for('upload_timetable'))
        
        file = request.files['timetable_file']
        
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('upload_timetable'))
        
        if file and file.filename.endswith('.csv'):
            try:
                import pandas as pd
                import io
                
                contents = file.read().decode('utf-8')
                df = pd.read_csv(io.StringIO(contents))
                
                required_columns = ['Day', 'Start Time', 'End Time', 'Subject']
                
                if not all(col in df.columns for col in required_columns):
                    flash('CSV must contain columns: Day, Start Time, End Time, Subject', 'error')
                    return redirect(url_for('upload_timetable'))
                
                Timetable.query.filter_by(student_id=current_user.id).delete()
                
                for _, row in df.iterrows():
                    try:
                        start_time = datetime.strptime(row['Start Time'], '%H:%M').time()
                        end_time = datetime.strptime(row['End Time'], '%H:%M').time()
                        
                        timetable = Timetable(
                            student_id=current_user.id,
                            day=row['Day'].strip(),
                            start_time=start_time,
                            end_time=end_time,
                            subject=row['Subject'].strip()
                        )
                        db.session.add(timetable)
                    except Exception as e:
                        continue
                
                db.session.commit()
                
                # Send personalized email with free time slot recommendations
                from utils.notification_service import NotificationService
                notification_service = NotificationService()
                success, message = notification_service.send_timetable_email(current_user.id)
                
                if success:
                    flash('Timetable uploaded successfully! 📧 We\'ve sent you personalized event recommendations based on your free time slots.', 'success')
                else:
                    flash('Timetable uploaded successfully! (Email notification failed: ' + message + ')', 'warning')
                
            except Exception as e:
                flash(f'Error processing file: {str(e)}', 'error')
        else:
            flash('Please upload a CSV file', 'error')
        
        return redirect(url_for('dashboard'))
    
    return render_template('upload_timetable.html')

@app.route('/profile')
@login_required
def profile():
    """Profile page"""
    return render_template('profile.html', user=current_user)

@app.route('/admin/refresh-events')
@login_required
def refresh_events():
    """Admin route to refresh sample events (for development)"""
    if current_user.username != 'admin':  # Simple admin check
        flash('Access denied', 'error')
        return redirect(url_for('dashboard'))
    
    # Delete all existing events
    Event.query.delete()
    db.session.commit()
    
    # Create new sample events
    today = datetime.now().date()
    sample_events = [
        # Monday events
        Event(
            title="AI & Machine Learning Workshop",
            description="Learn the fundamentals of AI and ML with hands-on projects using Python and TensorFlow.",
            category="Workshop",
            date=today + timedelta(days=(0 - today.weekday()) % 7 + 1),  # Next Monday
            time=datetime.now().time().replace(hour=10, minute=0),
            location="Computer Lab 101, Academic Block",
            organizer="CS Department",
            capacity=50,
            points_awarded=20
        ),
        # Tuesday events
        Event(
            title="Coding Hackathon 2024",
            description="24-hour coding competition with exciting prizes worth ₹50,000!",
            category="Hackathon",
            date=today + timedelta(days=(1 - today.weekday()) % 7 + 1),  # Next Tuesday
            time=datetime.now().time().replace(hour=14, minute=0),
            location="Main Auditorium",
            organizer="Coding Club",
            capacity=100,
            points_awarded=50
        ),
        # Wednesday events
        Event(
            title="Web Development Seminar",
            description="Expert talk on React 19, Next.js 14, and modern web technologies.",
            category="Seminar",
            date=today + timedelta(days=(2 - today.weekday()) % 7 + 1),  # Next Wednesday
            time=datetime.now().time().replace(hour=11, minute=0),
            location="Seminar Hall",
            organizer="IEEE Chapter",
            capacity=80,
            points_awarded=15
        ),
        # Thursday events
        Event(
            title="Data Science Masterclass",
            description="Deep dive into data analysis, visualization, and predictive modeling with Python.",
            category="Workshop",
            date=today + timedelta(days=(3 - today.weekday()) % 7 + 1),  # Next Thursday
            time=datetime.now().time().replace(hour=15, minute=0),
            location="Data Lab, Block B",
            organizer="Data Science Club",
            capacity=60,
            points_awarded=25
        ),
        # Friday events
        Event(
            title="Annual Cultural Fest",
            description="Celebration of arts, music, and culture with performances and competitions.",
            category="Cultural",
            date=today + timedelta(days=(4 - today.weekday()) % 7 + 1),  # Next Friday
            time=datetime.now().time().replace(hour=16, minute=0),
            location="College Ground",
            organizer="Cultural Committee",
            capacity=500,
            points_awarded=30
        ),
        # Saturday events
        Event(
            title="Robotics Innovation Challenge",
            description="Build and program robots to solve real-world problems in this hands-on competition.",
            category="Technical",
            date=today + timedelta(days=(5 - today.weekday()) % 7 + 1),  # Next Saturday
            time=datetime.now().time().replace(hour=9, minute=0),
            location="Robotics Lab",
            organizer="Robotics Club",
            capacity=40,
            points_awarded=35
        ),
        # Sunday events
        Event(
            title="Leadership & Soft Skills Workshop",
            description="Develop essential leadership qualities and communication skills for career success.",
            category="Workshop",
            date=today + timedelta(days=(6 - today.weekday()) % 7 + 1),  # Next Sunday
            time=datetime.now().time().replace(hour=10, minute=0),
            location="Auditorium",
            organizer="Student Council",
            capacity=150,
            points_awarded=15
        ),
        # Additional Monday event
        Event(
            title="Cybersecurity Fundamentals",
            description="Learn about network security, ethical hacking, and protecting digital assets.",
            category="Workshop",
            date=today + timedelta(days=(0 - today.weekday()) % 7 + 1),  # Next Monday
            time=datetime.now().time().replace(hour=14, minute=0),
            location="Cyber Lab",
            organizer="Security Club",
            capacity=30,
            points_awarded=20
        ),
        # Additional Wednesday event
        Event(
            title="Startup Pitch Competition",
            description="Present your innovative business ideas to investors and win funding opportunities.",
            category="Business",
            date=today + timedelta(days=(2 - today.weekday()) % 7 + 1),  # Next Wednesday
            time=datetime.now().time().replace(hour=16, minute=0),
            location="Business School",
            organizer="Entrepreneurship Cell",
            capacity=100,
            points_awarded=40
        ),
        # Additional Friday event
        Event(
            title="Environmental Sustainability Summit",
            description="Discuss climate change solutions and sustainable practices for a greener campus.",
            category="Seminar",
            date=today + timedelta(days=(4 - today.weekday()) % 7 + 1),  # Next Friday
            time=datetime.now().time().replace(hour=11, minute=0),
            location="Green Auditorium",
            organizer="Eco Club",
            capacity=200,
            points_awarded=10
        )
    ]
    
    for event in sample_events:
        db.session.add(event)
    db.session.commit()
    
    flash('✅ Sample events refreshed successfully!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/update-interests', methods=['POST'])
@login_required
def update_interests():
    """Update interests"""
    data = request.get_json()
    if data and 'interests' in data:
        current_user.interests = data['interests']
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False}), 400

# ==================== API ROUTES ====================

@app.route('/api/notifications')
@login_required
def get_notifications():
    """Get user notifications"""
    notifications = Notification.query.filter_by(
        student_id=current_user.id,
        is_read=False
    ).order_by(Notification.created_at.desc()).all()
    
    return jsonify([n.to_dict() for n in notifications])

@app.route('/api/notifications/mark-read/<int:notification_id>')
@login_required
def mark_notification_read(notification_id):
    """Mark notification as read"""
    notification = Notification.query.get(notification_id)
    if notification and notification.student_id == current_user.id:
        notification.is_read = True
        db.session.commit()
    return jsonify({'success': True})

@app.route('/api/user/events')
@login_required
def api_user_events():
    """Get user's registered events"""
    registrations = Registration.query.filter_by(
        student_id=current_user.id
    ).join(Event).filter(Event.date >= datetime.now().date()).all()
    
    events = []
    for reg in registrations:
        if reg.event:
            events.append({
                'id': reg.event.id,
                'title': reg.event.title,
                'date': reg.event.date.strftime('%b %d, %Y'),
                'time': reg.event.time.strftime('%I:%M %p'),
                'category': reg.event.category
            })
    
    return jsonify(events)



@app.route('/api/timetable/free-hours')
@login_required
def api_free_hours():
    """Get free hours for today"""
    from ai_modules.timetable_analyzer import TimetableAnalyzer
    
    analyzer = TimetableAnalyzer()
    free_slots = analyzer.get_free_slots(current_user.id)
    
    total_free_minutes = sum(slot['duration'] for slot in free_slots)
    free_hours = round(total_free_minutes / 60, 1)
    
    return jsonify({'free_hours': free_hours})

@app.route('/api/user/activity')
@login_required
def api_user_activity():
    """Get user activity for chart"""
    from datetime import datetime, timedelta
    
    dates = []
    counts = []
    
    for i in range(30, -1, -1):
        date = datetime.now().date() - timedelta(days=i)
        count = Registration.query.filter_by(
            student_id=current_user.id,
            attended=True
        ).join(Event).filter(Event.date == date).count()
        
        dates.append(date.strftime('%b %d'))
        counts.append(count)
    
    return jsonify({'dates': dates, 'counts': counts})

# ==================== CREATE TABLES ====================

with app.app_context():
    db.create_all()
    print("✅ Database tables created successfully!")
    
    # Check if there are any upcoming events (future events)
    upcoming_events_count = Event.query.filter(
        Event.date >= datetime.now().date()
    ).count()
    
    # If no upcoming events exist, create sample events
    if upcoming_events_count == 0:
        print("📅 No upcoming events found. Adding sample events...")
        
        # Delete old past events to keep database clean
        Event.query.filter(Event.date < datetime.now().date()).delete()
        db.session.commit()
        
        today = datetime.now().date()
        sample_events = [
            # Monday events
            Event(
                title="AI & Machine Learning Workshop",
                description="Learn the fundamentals of AI and ML with hands-on projects using Python and TensorFlow.",
                category="Workshop",
                date=today + timedelta(days=(0 - today.weekday()) % 7 + 1),  # Next Monday
                time=datetime.now().time().replace(hour=10, minute=0),
                location="Computer Lab 101, Academic Block",
                organizer="CS Department",
                capacity=50,
                points_awarded=20
            ),
            # Tuesday events
            Event(
                title="Coding Hackathon 2024",
                description="24-hour coding competition with exciting prizes worth ₹50,000!",
                category="Hackathon",
                date=today + timedelta(days=(1 - today.weekday()) % 7 + 1),  # Next Tuesday
                time=datetime.now().time().replace(hour=14, minute=0),
                location="Main Auditorium",
                organizer="Coding Club",
                capacity=100,
                points_awarded=50
            ),
            # Wednesday events
            Event(
                title="Web Development Seminar",
                description="Expert talk on React 19, Next.js 14, and modern web technologies.",
                category="Seminar",
                date=today + timedelta(days=(2 - today.weekday()) % 7 + 1),  # Next Wednesday
                time=datetime.now().time().replace(hour=11, minute=0),
                location="Seminar Hall",
                organizer="IEEE Chapter",
                capacity=80,
                points_awarded=15
            ),
            # Thursday events
            Event(
                title="Data Science Masterclass",
                description="Deep dive into data analysis, visualization, and predictive modeling with Python.",
                category="Workshop",
                date=today + timedelta(days=(3 - today.weekday()) % 7 + 1),  # Next Thursday
                time=datetime.now().time().replace(hour=15, minute=0),
                location="Data Lab, Block B",
                organizer="Data Science Club",
                capacity=60,
                points_awarded=25
            ),
            # Friday events
            Event(
                title="Annual Cultural Fest",
                description="Celebration of arts, music, and culture with performances and competitions.",
                category="Cultural",
                date=today + timedelta(days=(4 - today.weekday()) % 7 + 1),  # Next Friday
                time=datetime.now().time().replace(hour=16, minute=0),
                location="College Ground",
                organizer="Cultural Committee",
                capacity=500,
                points_awarded=30
            ),
            # Saturday events
            Event(
                title="Robotics Innovation Challenge",
                description="Build and program robots to solve real-world problems in this hands-on competition.",
                category="Technical",
                date=today + timedelta(days=(5 - today.weekday()) % 7 + 1),  # Next Saturday
                time=datetime.now().time().replace(hour=9, minute=0),
                location="Robotics Lab",
                organizer="Robotics Club",
                capacity=40,
                points_awarded=35
            ),
            # Sunday events
            Event(
                title="Leadership & Soft Skills Workshop",
                description="Develop essential leadership qualities and communication skills for career success.",
                category="Workshop",
                date=today + timedelta(days=(6 - today.weekday()) % 7 + 1),  # Next Sunday
                time=datetime.now().time().replace(hour=10, minute=0),
                location="Auditorium",
                organizer="Student Council",
                capacity=150,
                points_awarded=15
            ),
            # Additional Monday event
            Event(
                title="Cybersecurity Fundamentals",
                description="Learn about network security, ethical hacking, and protecting digital assets.",
                category="Workshop",
                date=today + timedelta(days=(0 - today.weekday()) % 7 + 1),  # Next Monday
                time=datetime.now().time().replace(hour=14, minute=0),
                location="Cyber Lab",
                organizer="Security Club",
                capacity=30,
                points_awarded=20
            ),
            # Additional Wednesday event
            Event(
                title="Startup Pitch Competition",
                description="Present your innovative business ideas to investors and win funding opportunities.",
                category="Business",
                date=today + timedelta(days=(2 - today.weekday()) % 7 + 1),  # Next Wednesday
                time=datetime.now().time().replace(hour=16, minute=0),
                location="Business School",
                organizer="Entrepreneurship Cell",
                capacity=100,
                points_awarded=40
            ),
            # Additional Friday event
            Event(
                title="Environmental Sustainability Summit",
                description="Discuss climate change solutions and sustainable practices for a greener campus.",
                category="Seminar",
                date=today + timedelta(days=(4 - today.weekday()) % 7 + 1),  # Next Friday
                time=datetime.now().time().replace(hour=11, minute=0),
                location="Green Auditorium",
                organizer="Eco Club",
                capacity=200,
                points_awarded=10
            )
        ]
        
        for event in sample_events:
            db.session.add(event)
        db.session.commit()
        print(f"✅ Added {len(sample_events)} sample events!")
    else:
        print(f"✅ Found {upcoming_events_count} upcoming events already in database")

# ==================== RUN APP ====================

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)