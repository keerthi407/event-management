# ai_modules/chatbot.py
import re
from datetime import datetime, timedelta
from models.event_model import Event, Registration
from models.user_model import Student
from ai_modules.recommendation_engine import RecommendationEngine
from ai_modules.timetable_analyzer import TimetableAnalyzer
from models.user_model import db

class CampusChatbot:
    
    def __init__(self):
        self.recommendation_engine = RecommendationEngine()
        self.analyzer = TimetableAnalyzer()
        self.context = {}
    
    def process_message(self, message, student_id=None):
        """
        Process user message and return appropriate response
        """
        message = message.lower().strip()
        
        # Get student info if available
        student = None
        if student_id:
            student = Student.query.get(student_id)
        
        # Greeting patterns
        if re.search(r'\b(hi|hello|hey|greetings)\b', message):
            return self._get_greeting(student)
        
        # Event related queries
        elif re.search(r'\b(event|workshop|seminar|hackathon)\b', message):
            return self._get_event_info(message, student_id)
        
        # Time/date related
        elif re.search(r'\b(today|tomorrow|this week|upcoming|this month)\b', message):
            return self._get_upcoming_events(message, student_id)
        
        # Registration help
        elif re.search(r'\b(register|sign up|join|how to join)\b', message):
            return self._get_registration_help(message, student_id)
        
        # Recommendations
        elif re.search(r'\b(recommend|suggest|what should i attend|for me)\b', message):
            return self._get_recommendations(student_id)
        
        # Location queries
        elif re.search(r'\b(where|location|place|venue)\b', message):
            return self._get_location_info(message)
        
        # Points and badges
        elif re.search(r'\b(point|badge|score|rank|level)\b', message):
            return self._get_points_info(student_id)
        
        # Schedule/Timetable
        elif re.search(r'\b(schedule|timetable|free time|busy|class)\b', message):
            return self._get_schedule_info(message, student_id)
        
        # Specific event search
        elif re.search(r'\b(find|search|looking for)\b', message):
            return self._search_events(message, student_id)
        
        # Help
        elif re.search(r'\b(help|what can you do|commands)\b', message):
            return self._get_help()
        
        # Default response
        else:
            return self._get_default_response()
    
    def _get_greeting(self, student):
        """Return greeting message"""
        if student:
            return f"""Hello {student.full_name or student.username}! 👋
            I'm your Campus Event Assistant.
            How can I help you today?"""
        return "Hello! 👋 I'm your Campus Event Assistant. I can help you find events, register, check your schedule, and more! What would you like to know?"
    
    def _get_event_info(self, message, student_id):
        """Provide information about specific events"""
        # Try to extract event name/topic
        event_keywords = message.replace('event', '').replace('workshop', '').replace('seminar', '').strip()
        
        if event_keywords and len(event_keywords) > 3:
            # Search for specific event
            events = Event.query.filter(
                Event.title.ilike(f'%{event_keywords}%'),
                Event.date >= datetime.now().date()
            ).limit(3).all()
            
            if events:
                response = f"I found {len(events)} event(s) matching '{event_keywords}':\n\n"
                for event in events:
                    response += self._format_event_summary(event)
                return response
        
        # Get upcoming events
        all_events = Event.query.filter(
            Event.date >= datetime.now().date()
        ).order_by(Event.date).limit(5).all()
        
        if not all_events:
            return "There are no upcoming events at the moment. Check back later!"
        
        response = "Here are some upcoming events:\n\n"
        for event in all_events:
            response += self._format_event_summary(event)
        
        response += "\nWhich event would you like to know more about? You can ask me to find specific events!"
        return response
    
    def _format_event_summary(self, event):
        """Format event summary for chatbot response"""
        available_seats = event.get_available_seats()
        seats_text = f"✅ {available_seats} seats available" if available_seats != float('inf') else "✅ Unlimited seats"
        
        return f"""📅 **{event.title}**
   🏷️ Category: {event.category}
   📍 {event.location or 'Campus'} | {event.date.strftime('%A, %b %d')} at {event.time.strftime('%I:%M %p')}
   {seats_text}
   🎯 {event.points_awarded} points
   
"""
    
    def _get_upcoming_events(self, message, student_id):
        """Get events based on time period"""
        today = datetime.now().date()
        
        if 'today' in message:
            events = Event.query.filter(Event.date == today).all()
            period = "today"
        elif 'tomorrow' in message:
            events = Event.query.filter(Event.date == today + timedelta(days=1)).all()
            period = "tomorrow"
        elif 'this week' in message:
            end_week = today + timedelta(days=7 - today.weekday())
            events = Event.query.filter(Event.date.between(today, end_week)).all()
            period = "this week"
        elif 'this month' in message:
            end_month = today.replace(day=28) + timedelta(days=4)
            events = Event.query.filter(Event.date.between(today, end_month)).all()
            period = "this month"
        else:
            events = Event.query.filter(Event.date >= today).order_by(Event.date).limit(5).all()
            period = "upcoming"
        
        if not events:
            return f"No events found {period}. Check back later!"
        
        response = f"Here are events {period}:\n\n"
        for event in events:
            response += f"• **{event.title}** - {event.date.strftime('%b %d')} at {event.time.strftime('%I:%M %p')} | {event.location}\n"
        
        return response
    
    def _get_registration_help(self, message, student_id):
        """Help with event registration"""
        if not student_id:
            return "Please log in to register for events! After logging in, you can register from the Events page."
        
        # Check if user wants to register for specific event
        event_match = re.search(r'register (?:for )?(\w+)', message)
        if event_match:
            event_name = event_match.group(1)
            events = Event.query.filter(
                Event.title.ilike(f'%{event_name}%'),
                Event.date >= datetime.now().date()
            ).limit(3).all()
            
            if events:
                return f"I found these events:\n" + "\n".join([f"• {e.title} on {e.date.strftime('%b %d')}" for e in events]) + "\n\nTo register, go to Events page and click Register next to the event."
        
        return """To register for an event:

1. Go to the **Events** page from the navigation menu
2. Find the event you're interested in
3. Click the **Register** button
4. Confirm your registration

You'll receive a confirmation and reminder before the event!

Would you like me to show you current events you can register for?"""
    
    def _get_recommendations(self, student_id):
        """Get personalized event recommendations"""
        if not student_id:
            return "Please log in to get personalized recommendations! After logging in, I can suggest events based on your interests and schedule."
        
        recommendations = self.recommendation_engine.get_personalized_recommendations(student_id, limit=5)
        
        if not recommendations:
            return "No event recommendations available right now. Try uploading your timetable or updating your interests to get better suggestions!"
        
        response = "🎯 Based on your interests and schedule, here are my top recommendations:\n\n"
        for i, event in enumerate(recommendations, 1):
            response += f"{i}. **{event.title}**\n"
            response += f"   📅 {event.date.strftime('%A, %b %d')} at {event.time.strftime('%I:%M %p')}\n"
            response += f"   🎯 Category: {event.category}\n"
            response += f"   ⭐ Worth {event.points_awarded} points\n\n"
        
        response += "Would you like to register for any of these? Just ask me about a specific event!"
        return response
    
    def _get_location_info(self, message):
        """Provide location information with campus map integration"""
        locations = {
            'lab': 'Computer Science Labs are in the Academic Block, 2nd floor. Open from 8 AM - 8 PM.',
            'auditorium': 'Main Auditorium is near the admin building. Capacity: 500 people.',
            'seminar': 'Seminar Hall is in the Academic Block, ground floor. Has projector and AV facilities.',
            'cafeteria': 'Cafeteria is next to the sports complex. Open 8 AM - 8 PM.',
            'library': 'Library is in the Central Block, 3rd floor. Open 8 AM - 10 PM.',
            'sports': 'Sports Complex is behind the academic block. Includes basketball, badminton, and cricket grounds.',
            'placement': 'Placement Cell is in the Admin Building, Room 101.',
            'club': 'Student Clubs Office is in the Student Activity Center.'
        }
        
        for key, value in locations.items():
            if key in message:
                return f"📍 **{key.title()} Location**:\n{value}\n\nNeed directions? Check the campus map on your dashboard!"
        
        return "You can find event locations on the event details page. Which specific location are you looking for? (e.g., lab, auditorium, library, cafeteria, sports complex)"
    
    def _get_points_info(self, student_id):
        """Get points and badge information with progress"""
        if not student_id:
            return "Please log in to see your points and badges! After logging in, track your progress and earn rewards for attending events."
        
        from utils.gamification_service import GamificationService
        gamification = GamificationService()
        stats = gamification.get_student_stats(student_id)
        
        if not stats:
            return "Could not retrieve your points. Please try again."
        
        student = stats['student']
        
        response = f"""⭐ **Your Stats** ⭐

🏆 Current Badge: {stats['current_badge']['icon']} {stats['current_badge']['name']}
📊 Total Points: {stats['total_points']}
🎯 Events Attended: {stats['total_events_attended']}
"""
        
        if stats['next_badge']:
            response += f"\n📈 Progress to {stats['next_badge']} Badge:\n"
            response += f"   {stats['next_badge_progress']:.0f}% complete\n"
            response += f"   Need {int(100 - stats['next_badge_progress'])} more points!\n"
        
        response += f"""
🎯 How to earn more points:
• Attend events: 10-50 points per event
• Complete achievements: 10-50 bonus points
• Participate actively in workshops
• Register early for popular events

Keep attending events to level up! 🚀"""
        
        return response
    
    def _get_schedule_info(self, message, student_id):
        """Get schedule and availability information"""
        if not student_id:
            return "Please log in to check your schedule! After logging in, upload your timetable to get personalized availability insights."
        
        if 'free' in message or 'free time' in message:
            # Get free slots for today
            free_slots = self.analyzer.get_free_slots(student_id)
            
            if not free_slots:
                return "No free time available today! You have classes all day. Check tomorrow's schedule?"
            
            response = "📅 **Today's Free Time Slots**:\n\n"
            for slot in free_slots:
                response += f"• {slot['start_str']} - {slot['end_str']} ({slot['duration']} minutes free)\n"
            
            # Add event suggestions for free slots
            events_today = Event.query.filter(Event.date == datetime.now().date()).all()
            if events_today:
                response += "\n✨ Events happening during your free time:\n"
                for event in events_today:
                    event_time = datetime.combine(event.date, event.time)
                    for slot in free_slots:
                        if slot['start'] <= event_time <= slot['end']:
                            response += f"• {event.title} at {event.time.strftime('%I:%M %p')}\n"
                            break
            
            return response
        
        elif 'busy' in message:
            # Get busy slots
            timetable_entries = self.analyzer.analyze_attendance_pattern(student_id)
            if timetable_entries['total_classes'] > 0:
                return f"You have {timetable_entries['total_classes']} classes scheduled this week. Your busiest day is {timetable_entries['busiest_day']} and freest day is {timetable_entries['freest_day']}. Would you like to see today's schedule?"
            else:
                return "You haven't uploaded your timetable yet! Go to 'My Timetable' to upload your schedule and get personalized recommendations."
        
        else:
            return "To check your schedule, tell me if you want to see free time, busy periods, or specific day's schedule. You can also upload your timetable from the dashboard!"
    
    def _search_events(self, message, student_id):
        """Search for specific events"""
        # Extract search query
        search_terms = re.sub(r'\b(find|search|looking for|show me)\b', '', message).strip()
        
        if not search_terms or len(search_terms) < 3:
            return "What kind of event are you looking for? Try searching by category, date, or topic!"
        
        # Search in title, description, category
        events = Event.query.filter(
            (Event.title.ilike(f'%{search_terms}%') |
             Event.description.ilike(f'%{search_terms}%') |
             Event.category.ilike(f'%{search_terms}%')),
            Event.date >= datetime.now().date()
        ).limit(5).all()
        
        if not events:
            return f"No events found matching '{search_terms}'. Try different keywords or check back later!"
        
        response = f"🔍 Found {len(events)} event(s) matching '{search_terms}':\n\n"
        for event in events:
            response += f"• **{event.title}** - {event.date.strftime('%b %d')} at {event.time.strftime('%I:%M %p')}\n"
            response += f"  Category: {event.category} | Location: {event.location or 'Campus'}\n\n"
        
        return response
    
    def _get_help(self):
        """Get help information"""
        return """🤖 **Campus Event Assistant Help** 🤖

I can help you with:

📅 **Events**
• "Show upcoming events"
• "What's happening today?"
• "Find workshops about AI"

📍 **Locations**
• "Where is the auditorium?"
• "Lab location"

🎯 **Recommendations**
• "Recommend events for me"
• "What should I attend?"

⭐ **Points & Badges**
• "Show my points"
• "How do I earn more points?"

📊 **Schedule**
• "When am I free?"
• "Show today's schedule"
• "Am I busy tomorrow?"

📝 **Registration**
• "How to register?"
• "Register for AI workshop"

Just type your question naturally and I'll help! 💬"""
    
    def _get_default_response(self):
        """Default response when message not understood"""
        return "I'm not sure I understood. Could you rephrase that? You can ask me about events, recommendations, registration, or type 'help' to see what I can do! 🤔"