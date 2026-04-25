# utils/background_services.py
import threading
import time
from datetime import datetime
from utils.notification_service import NotificationService
from utils.gamification_service import GamificationService

class BackgroundServices:
    
    def __init__(self):
        self.notification_service = NotificationService()
        self.gamification_service = GamificationService()
        self.running = False
    
    def start(self):
        """Start background services"""
        self.running = True
        thread = threading.Thread(target=self._run_services, daemon=True)
        thread.start()
        print("Background services started")
    
    def stop(self):
        """Stop background services"""
        self.running = False
        print("Background services stopped")
    
    def _run_services(self):
        """Run all background services"""
        while self.running:
            try:
                current_hour = datetime.now().hour
                current_minute = datetime.now().minute
                
                # Run daily tasks at specific times
                if current_hour == 9 and current_minute == 0:
                    # Send event reminders
                    reminders = self.notification_service.send_event_reminders()
                    print(f"[{datetime.now()}] Sent {reminders} event reminders")
                
                if current_hour == 10 and current_minute == 0 and datetime.now().weekday() == 0:
                    # Weekly recommendations on Monday
                    recommendations = self.notification_service.send_weekly_recommendations()
                    print(f"[{datetime.now()}] Sent {recommendations} weekly recommendations")
                
                # Check for expired registrations (every hour)
                if current_minute == 30:
                    self._check_expired_registrations()
                
                time.sleep(60)  # Check every minute
                
            except Exception as e:
                print(f"Background service error: {e}")
                time.sleep(60)
    
    def _check_expired_registrations(self):
        """Check and update expired registrations"""
        from models.event_model import Registration, Event
        from models.user_model import db
        from datetime import datetime
        
        # Find events that have passed
        today = datetime.now().date()
        events_passed = Event.query.filter(Event.date < today).all()
        
        for event in events_passed:
            registrations = Registration.query.filter_by(event_id=event.id, attended=False).all()
            for reg in registrations:
                reg.status = 'expired'
                db.session.commit()