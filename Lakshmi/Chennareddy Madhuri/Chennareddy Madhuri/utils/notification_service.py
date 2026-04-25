# utils/notification_service.py
from models.user_model import db, Student
from models.event_model import Notification, Registration, Event
from datetime import datetime, timedelta
from ai_modules.recommendation_engine import RecommendationEngine
from ai_modules.timetable_analyzer import TimetableAnalyzer
import threading
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

class NotificationService:
    
    def __init__(self):
        self.recommendation_engine = RecommendationEngine()
        self.analyzer = TimetableAnalyzer()
    
    def create_notification(self, student_id, event_id, message, notification_type):
        """Create a new notification"""
        notification = Notification(
            student_id=student_id,
            event_id=event_id,
            message=message,
            type=notification_type,
            is_read=False,
            created_at=datetime.utcnow()
        )
        db.session.add(notification)
        db.session.commit()
        return notification
    
    def send_event_reminders(self):
        """Send reminders for events happening tomorrow"""
        tomorrow = datetime.now().date() + timedelta(days=1)
        
        # Get all registrations for tomorrow's events
        registrations = Registration.query.join(Event).filter(
            Event.date == tomorrow
        ).all()
        
        reminders_sent = 0
        for reg in registrations:
            event = reg.event
            message = f"🔔 REMINDER: {event.title} is tomorrow at {event.time.strftime('%I:%M %p')} at {event.location or 'campus'}. Don't forget to attend!"
            
            self.create_notification(
                student_id=reg.student_id,
                event_id=event.id,
                message=message,
                notification_type='reminder'
            )
            reminders_sent += 1
        
        return reminders_sent
    
    def send_weekly_recommendations(self):
        """Send weekly personalized event recommendations to all students"""
        students = Student.query.all()
        recommendations_sent = 0
        
        for student in students:
            # Get recommendations for next week
            recommendations = self.recommendation_engine.get_personalized_recommendations(
                student.id, limit=5
            )
            
            if recommendations:
                message = f"🎯 Your weekly event recommendations!\n\n"
                for i, event in enumerate(recommendations[:3], 1):
                    message += f"{i}. {event.title} - {event.date.strftime('%b %d')} at {event.time.strftime('%I:%M %p')}\n"
                message += f"\nCheck dashboard for more details!"
                
                self.create_notification(
                    student_id=student.id,
                    event_id=None,
                    message=message,
                    notification_type='suggestion'
                )
                recommendations_sent += 1
        
        return recommendations_sent
    
    def send_new_event_alerts(self, event):
        """Send alerts for new events to interested students"""
        # Find students interested in this event category
        students = Student.query.filter(
            Student.interests.like(f'%{event.category}%')
        ).all()
        
        alerts_sent = 0
        for student in students:
            # Check if student is free during event
            event_datetime = datetime.combine(event.date, event.time)
            event_duration = 60
            if event.end_time:
                event_end = datetime.combine(event.date, event.end_time)
                event_duration = (event_end - event_datetime).seconds // 60
            
            is_free, reason, _ = self.analyzer.is_student_free(
                student.id, event_datetime, event_duration
            )
            
            if is_free:
                message = f"✨ NEW EVENT: {event.title} on {event.date.strftime('%b %d')} at {event.time.strftime('%I:%M %p')}. Based on your interest in {event.category}, you might like this!"
                self.create_notification(
                    student_id=student.id,
                    event_id=event.id,
                    message=message,
                    notification_type='alert'
                )
                alerts_sent += 1
        
        return alerts_sent
    
    def send_busy_time_suggestions(self, student_id):
        """Send suggestions for events during busy times (alternative times)"""
        student = Student.query.get(student_id)
        if not student:
            return
        
        # Get events that student might be interested in but conflicts with schedule
        recommendations = self.recommendation_engine.get_personalized_recommendations(
            student_id, limit=10, include_unavailable=True
        )
        
        suggestions = []
        for rec in recommendations:
            if not rec['is_free']:
                suggestions.append(rec)
        
        if suggestions:
            message = f"💡 Found {len(suggestions)} events that match your interests but conflict with your schedule!\n\n"
            message += "Check if you can reschedule or find alternative times:\n"
            for rec in suggestions[:3]:
                message += f"• {rec['event'].title} - {rec['reason']}\n"
            
            self.create_notification(
                student_id=student_id,
                event_id=None,
                message=message,
                notification_type='suggestion'
            )
    
    def send_points_milestone_notification(self, student_id, old_points, new_points):
        """Send notification when student reaches new points milestone"""
        milestones = [50, 100, 200, 350]
        
        for milestone in milestones:
            if old_points < milestone <= new_points:
                badge_name = ''
                if milestone == 50:
                    badge_name = 'Bronze'
                elif milestone == 100:
                    badge_name = 'Silver'
                elif milestone == 200:
                    badge_name = 'Gold'
                elif milestone == 350:
                    badge_name = 'Platinum'
                
                message = f"🏆 CONGRATULATIONS! 🏆\n\nYou've reached {milestone} points and earned the {badge_name} badge! Keep attending events to level up!"
                
                self.create_notification(
                    student_id=student_id,
                    event_id=None,
                    message=message,
                    notification_type='alert'
                )
                break
    
    def send_timetable_email(self, student_id):
        """Send personalized email with free time slot recommendations based on timetable"""
        student = Student.query.get(student_id)
        if not student or not student.email:
            return False, "Student or email not found"
        
        try:
            # Get upcoming events (future events only)
            upcoming_events = Event.query.filter(
                Event.date >= datetime.now().date()
            ).order_by(Event.date, Event.time).all()
            
            if not upcoming_events:
                return False, "No upcoming events to recommend"
            
            # Analyze free slots for each day of the week
            days_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            recommendations_by_day = {}
            
            for day in days_order:
                # Get free slots for this day (using next occurrence of this day)
                today = datetime.now().date()
                days_until_day = (days_order.index(day) - today.weekday()) % 7
                if days_until_day == 0:
                    days_until_day = 7  # Get next week if today
                target_date = today + timedelta(days=days_until_day)
                
                free_slots = self.analyzer.get_free_slots(student_id, target_date)
                
                if free_slots:
                    day_recommendations = []
                    
                    # First, find events that occur on this day of the week
                    for event in upcoming_events:
                        event_day_name = event.date.strftime('%A')
                        if event_day_name == day:
                            event_datetime = datetime.combine(event.date, event.time)
                            event_duration = 60
                            if event.end_time:
                                event_end = datetime.combine(event.date, event.end_time)
                                event_duration = (event_end - event_datetime).seconds // 60
                            
                            is_free, reason, _ = self.analyzer.is_student_free(
                                student_id, event_datetime, event_duration
                            )
                            
                            if is_free:
                                # Find the matching free slot
                                matching_slot = None
                                for slot in free_slots:
                                    slot_start = slot['start'].time()
                                    slot_end = slot['end'].time()
                                    if slot_start <= event.time <= slot_end:
                                        matching_slot = slot
                                        break
                                
                                day_recommendations.append({
                                    'event': event,
                                    'free_slot': matching_slot
                                })
                    
                    if day_recommendations:
                        recommendations_by_day[day] = day_recommendations[:3]  # Limit to 3 per day
            
            # If no day-specific matches, try to find any free slots and suggest general events
            if not recommendations_by_day:
                # Get free slots for the next 7 days
                for i in range(7):
                    target_date = datetime.now().date() + timedelta(days=i+1)
                    day_name = target_date.strftime('%A')
                    free_slots = self.analyzer.get_free_slots(student_id, target_date)
                    
                    if free_slots:
                        day_recs = []
                        for slot in free_slots[:2]:  # Take top 2 free slots
                            # Find any upcoming event that could fit
                            for event in upcoming_events[:5]:  # Check first 5 events
                                event_day_name = event.date.strftime('%A')
                                if event_day_name == day_name:
                                    slot_start = slot['start'].time()
                                    slot_end = slot['end'].time()
                                    if slot_start <= event.time <= slot_end:
                                        is_free, _, _ = self.analyzer.is_student_free(
                                            student_id,
                                            datetime.combine(event.date, event.time),
                                            60
                                        )
                                        if is_free:
                                            day_recs.append({
                                                'event': event,
                                                'free_slot': slot
                                            })
                                            break
                        
                        if day_recs:
                            recommendations_by_day[day_name] = day_recs[:2]
            
            if not recommendations_by_day:
                # Fallback: Just recommend the first few upcoming events with free slot info
                for event in upcoming_events[:3]:
                    day_name = event.date.strftime('%A')
                    target_date = datetime.now().date() + timedelta(days=(days_order.index(day_name) - datetime.now().date().weekday()) % 7 + 1)
                    free_slots = self.analyzer.get_free_slots(student_id, target_date)
                    
                    if free_slots:
                        is_free, _, _ = self.analyzer.is_student_free(
                            student_id,
                            datetime.combine(event.date, event.time),
                            60
                        )
                        if is_free:
                            if day_name not in recommendations_by_day:
                                recommendations_by_day[day_name] = []
                            recommendations_by_day[day_name].append({
                                'event': event,
                                'free_slot': free_slots[0] if free_slots else None
                            })
                
                if not recommendations_by_day:
                    return False, "No matching free slots with events"
            
            # Build email content
            subject = "📅 Your Free Time Slots - Event Recommendations!"
            
            body = f"""
Hello {student.full_name or student.username}! 👋

We've analyzed your timetable and found some free time slots where you could attend exciting campus events!

"""
            for day in days_order:
                if day in recommendations_by_day:
                    body += f"\n🗓️ {day.upper()}:\n"
                    for rec in recommendations_by_day[day]:
                        event = rec['event']
                        body += f"   • {event.title}\n"
                        body += f"     📆 {event.date.strftime('%B %d, %Y')} at {event.time.strftime('%I:%M %p')}\n"
                        body += f"     📍 {event.location or 'Campus'}\n"
                        if rec['free_slot']:
                            body += f"     ⏰ Your free time: {rec['free_slot']['start_str']} - {rec['free_slot']['end_str']}\n"
                        body += "\n"
            
            body += """
🎯 Ready to register? Visit your dashboard to sign up for these events!
🔗 Login to: http://localhost:5000/dashboard

Don't miss out on these opportunities to learn, network, and earn points! 🌟

Best regards,
Smart Campus Event Hub Team
"""
            
            # Send email
            self._send_email(student.email, subject, body)
            
            # Also create an in-app notification
            message = "📧 We've sent you personalized event recommendations based on your free time slots! Check your email."
            self.create_notification(
                student_id=student_id,
                event_id=None,
                message=message,
                notification_type='suggestion'
            )
            
            return True, f"Email sent with {sum(len(v) for v in recommendations_by_day.values())} recommendations"
            
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def _send_email(self, to_email, subject, body):
        """Send email using Gmail SMTP"""
        try:
            # Email configuration
            sender_email = "lakshmimaguluri2026@gmail.com"
            sender_password = "dklg bime tqaf dsct"  # App password
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Attach body
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            with smtplib.SMTP('smtp.gmail.com', 587) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.send_message(msg)
            
            print(f"✅ Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Email sending failed: {e}")
            return False

    def run_notification_engine(self):
        """Background thread to run notification checks periodically"""
        while True:
            try:
                # Send reminders for tomorrow's events (once a day)
                if datetime.now().hour == 9:  # Run at 9 AM
                    reminders = self.send_event_reminders()
                    print(f"Sent {reminders} event reminders")
                
                # Send weekly recommendations (every Sunday)
                if datetime.now().weekday() == 6 and datetime.now().hour == 10:
                    recommendations = self.send_weekly_recommendations()
                    print(f"Sent {recommendations} weekly recommendations")
                
                import time
                time.sleep(3600)  # Check every hour
                
            except Exception as e:
                print(f"Notification service error: {e}")
                import time
                time.sleep(300)  # Wait 5 minutes on error
