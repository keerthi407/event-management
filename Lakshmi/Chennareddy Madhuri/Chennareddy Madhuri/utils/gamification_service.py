# utils/gamification_service.py
from models.user_model import db, Student
from models.event_model import Registration, Event
from datetime import datetime

class GamificationService:
    
    def __init__(self):
        self.badges = {
            'beginner': {'points': 0, 'icon': '🌱', 'name': 'Beginner'},
            'bronze': {'points': 50, 'icon': '🥉', 'name': 'Bronze Explorer'},
            'silver': {'points': 100, 'icon': '🥈', 'name': 'Silver Achiever'},
            'gold': {'points': 200, 'icon': '🥇', 'name': 'Gold Champion'},
            'platinum': {'points': 350, 'icon': '💎', 'name': 'Platinum Master'}
        }
        
        self.achievements = {
            'first_event': {'points': 10, 'name': 'First Steps', 'description': 'Attended first event'},
            'event_master': {'points': 50, 'name': 'Event Master', 'description': 'Attended 10 events'},
            'diverse_interests': {'points': 30, 'name': 'Diverse Interests', 'description': 'Attended events in 5 different categories'},
            'weekend_warrior': {'points': 25, 'name': 'Weekend Warrior', 'description': 'Attended 5 weekend events'},
            'early_bird': {'points': 15, 'name': 'Early Bird', 'description': 'Attended 3 morning events'},
            'night_owl': {'points': 15, 'name': 'Night Owl', 'description': 'Attended 3 evening events'},
            'social_butterfly': {'points': 40, 'name': 'Social Butterfly', 'description': 'Attended events with 50+ participants'},
            'dedicated_learner': {'points': 35, 'name': 'Dedicated Learner', 'description': 'Attended 5 workshops/seminars'}
        }
    
    def award_points(self, student_id, points, reason):
        """Award points to student and update badge"""
        student = Student.query.get(student_id)
        if not student:
            return False
        
        old_points = student.points
        student.add_points(points)
        
        # Check for milestone achievements
        self._check_milestones(student, old_points)
        
        db.session.commit()
        return True
    
    def process_event_attendance(self, registration_id):
        """Process attendance and award points"""
        registration = Registration.query.get(registration_id)
        if not registration or registration.attended:
            return False
        
        # Mark as attended
        registration.attended = True
        
        # Award points if not already awarded
        if not registration.points_awarded and registration.event:
            points = registration.event.points_awarded or 10
            self.award_points(registration.student_id, points, f"Attended {registration.event.title}")
            registration.points_awarded = True
            
            # Check for achievement unlocks
            self._check_achievements(registration.student_id)
        
        db.session.commit()
        return True
    
    def _check_milestones(self, student, old_points):
        """Check and update badge based on points"""
        current_badge = student.badge
        
        # Determine new badge
        if student.points >= 350:
            new_badge = 'platinum'
        elif student.points >= 200:
            new_badge = 'gold'
        elif student.points >= 100:
            new_badge = 'silver'
        elif student.points >= 50:
            new_badge = 'bronze'
        else:
            new_badge = 'beginner'
        
        if new_badge != current_badge:
            student.badge = new_badge
            # Create notification for badge upgrade
            from utils.notification_service import NotificationService
            NotificationService().create_notification(
                student_id=student.id,
                event_id=None,
                message=f"🎉 Congratulations! You've earned the {self.badges[new_badge]['name']} badge! 🎉",
                notification_type='alert'
            )
    
    def _check_achievements(self, student_id):
        """Check and unlock achievements"""
        student = Student.query.get(student_id)
        if not student:
            return
        
        # Get all attended events
        attended_events = Registration.query.filter_by(
            student_id=student_id,
            attended=True
        ).all()
        
        events_attended = [reg.event for reg in attended_events if reg.event]
        
        # Check first event achievement
        if len(events_attended) == 1:
            self._unlock_achievement(student_id, 'first_event')
        
        # Check event master (10 events)
        if len(events_attended) >= 10:
            self._unlock_achievement(student_id, 'event_master')
        
        # Check diverse interests
        categories = set()
        for event in events_attended:
            if event.category:
                categories.add(event.category)
        if len(categories) >= 5:
            self._unlock_achievement(student_id, 'diverse_interests')
        
        # Check weekend warrior
        weekend_events = [e for e in events_attended if e.date.weekday() in [5, 6]]  # Saturday, Sunday
        if len(weekend_events) >= 5:
            self._unlock_achievement(student_id, 'weekend_warrior')
        
        # Check early bird (events before 10 AM)
        early_events = [e for e in events_attended if e.time.hour < 10]
        if len(early_events) >= 3:
            self._unlock_achievement(student_id, 'early_bird')
        
        # Check night owl (events after 6 PM)
        night_events = [e for e in events_attended if e.time.hour >= 18]
        if len(night_events) >= 3:
            self._unlock_achievement(student_id, 'night_owl')
        
        # Check social butterfly (events with >50 capacity)
        large_events = [e for e in events_attended if e.capacity and e.capacity > 50]
        if len(large_events) >= 5:
            self._unlock_achievement(student_id, 'social_butterfly')
        
        # Check dedicated learner
        learning_events = [e for e in events_attended if e.category in ['Workshop', 'Seminar', 'Guest Lecture']]
        if len(learning_events) >= 5:
            self._unlock_achievement(student_id, 'dedicated_learner')
    
    def _unlock_achievement(self, student_id, achievement_key):
        """Unlock achievement and award points"""
        achievement = self.achievements.get(achievement_key)
        if not achievement:
            return
        
        # Check if already unlocked (you'd need an achievements table for this)
        # For now, just award points if not already awarded
        self.award_points(student_id, achievement['points'], f"Unlocked achievement: {achievement['name']}")
        
        from utils.notification_service import NotificationService
        NotificationService().create_notification(
            student_id=student_id,
            event_id=None,
            message=f"🏅 Achievement Unlocked: {achievement['name']}!\n{achievement['description']}\nEarned {achievement['points']} points!",
            notification_type='alert'
        )
    
    def get_student_stats(self, student_id):
        """Get comprehensive statistics for a student"""
        student = Student.query.get(student_id)
        if not student:
            return None
        
        # Get registration stats
        registrations = Registration.query.filter_by(student_id=student_id).all()
        attended = [r for r in registrations if r.attended]
        
        # Category distribution
        category_counts = {}
        for reg in attended:
            if reg.event and reg.event.category:
                cat = reg.event.category
                category_counts[cat] = category_counts.get(cat, 0) + 1
        
        # Monthly activity
        monthly_activity = {}
        for reg in attended:
            if reg.event:
                month = reg.event.date.strftime('%Y-%m')
                monthly_activity[month] = monthly_activity.get(month, 0) + 1
        
        # Next badge progress
        next_badge = None
        progress = 0
        if student.points < 50:
            next_badge = 'Bronze'
            progress = (student.points / 50) * 100
        elif student.points < 100:
            next_badge = 'Silver'
            progress = ((student.points - 50) / 50) * 100
        elif student.points < 200:
            next_badge = 'Gold'
            progress = ((student.points - 100) / 100) * 100
        elif student.points < 350:
            next_badge = 'Platinum'
            progress = ((student.points - 200) / 150) * 100
        
        return {
            'student': student,
            'total_events_attended': len(attended),
            'total_points': student.points,
            'current_badge': self.badges[student.badge],
            'next_badge': next_badge,
            'next_badge_progress': progress,
            'category_distribution': category_counts,
            'monthly_activity': monthly_activity,
            'achievements_unlocked': []  # Would need achievements table
        }
    
    def get_leaderboard(self, limit=20):
        """Get leaderboard of top students"""
        top_students = Student.query.order_by(Student.points.desc()).limit(limit).all()
        
        leaderboard = []
        for i, student in enumerate(top_students, 1):
            leaderboard.append({
                'rank': i,
                'student': student,
                'points': student.points,
                'badge': self.badges[student.badge],
                'events_attended': Registration.query.filter_by(
                    student_id=student.id,
                    attended=True
                ).count()
            })
        
        return leaderboard