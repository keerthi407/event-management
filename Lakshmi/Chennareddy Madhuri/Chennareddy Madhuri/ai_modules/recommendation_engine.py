# ai_modules/recommendation_engine.py
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from models.event_model import Event, Registration
from models.user_model import Student
from ai_modules.timetable_analyzer import TimetableAnalyzer
from datetime import datetime, timedelta
import math

class RecommendationEngine:
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
        self.analyzer = TimetableAnalyzer()
    
    def get_personalized_recommendations(self, student_id, limit=10, include_unavailable=False):
        """
        Get personalized event recommendations based on:
        - Student interests (30%)
        - Past participation (25%)
        - Time availability (30%)
        - Event popularity (15%)
        """
        student = Student.query.get(student_id)
        if not student:
            return []
        
        # Get all upcoming events (next 30 days)
        upcoming_events = Event.query.filter(
            Event.date >= datetime.now().date(),
            Event.date <= datetime.now().date() + timedelta(days=30)
        ).order_by(Event.date).all()
        
        if not upcoming_events:
            return []
        
        # Get student's past registrations
        past_registrations = [reg.event_id for reg in student.registrations]
        registered_event_ids = set(past_registrations)
        
        # Get student's interests
        student_interests = student.get_interests_list()
        
        # Analyze attendance pattern
        attendance_pattern = self.analyzer.analyze_attendance_pattern(student_id)
        
        # Calculate scores for each event
        event_scores = []
        
        for event in upcoming_events:
            # Skip already registered events
            if event.id in registered_event_ids:
                continue
            
            # Calculate individual scores
            interest_score = self._calculate_interest_score(event, student_interests)
            participation_score = self._calculate_participation_score(event, student)
            time_score = self._calculate_time_score(event, student_id)
            popularity_score = self._calculate_popularity_score(event)
            category_match_score = self._calculate_category_match_score(event, student)
            
            # Weighted combination
            total_score = (
                interest_score * 0.30 +
                participation_score * 0.25 +
                time_score * 0.30 +
                popularity_score * 0.10 +
                category_match_score * 0.05
            )
            
            # Bonus for events on free days
            if attendance_pattern['freest_day'] and event.date.strftime('%A') == attendance_pattern['freest_day']:
                total_score *= 1.2
            
            event_scores.append({
                'event': event,
                'total_score': total_score,
                'breakdown': {
                    'interest': interest_score,
                    'participation': participation_score,
                    'time': time_score,
                    'popularity': popularity_score,
                    'category_match': category_match_score
                },
                'is_free': time_score > 0
            })
        
        # Sort by total score
        event_scores.sort(key=lambda x: x['total_score'], reverse=True)
        
        if include_unavailable:
            return event_scores[:limit]
        else:
            # Return only events where student is free (or at least not conflicting)
            filtered = [item for item in event_scores if item['is_free']]
            return [item['event'] for item in filtered[:limit]]
    
    def _calculate_interest_score(self, event, student_interests):
        """Calculate how well event matches student interests"""
        if not student_interests:
            return 0.5
        
        # Combine event text for analysis
        event_text = f"{event.title} {event.description or ''} {event.category}".lower()
        
        # Count matching interests with weights
        matches = 0
        for interest in student_interests:
            interest_lower = interest.lower()
            if interest_lower in event_text:
                # Check if it's a significant match (not just substring)
                if len(interest_lower) > 3:
                    matches += 1.5
                else:
                    matches += 1
        
        # Normalize score
        max_possible = len(student_interests) * 1.5
        score = min(matches / max_possible, 1.0) if max_possible > 0 else 0.5
        
        return score
    
    def _calculate_participation_score(self, event, student):
        """Calculate score based on student's past participation"""
        past_registrations = student.registrations
        
        if not past_registrations:
            return 0.5
        
        # Check participation in similar categories
        same_category_count = 0
        for reg in past_registrations:
            if reg.event and reg.event.category == event.category:
                same_category_count += 1
        
        # Check participation with same organizer
        same_organizer_count = 0
        for reg in past_registrations:
            if reg.event and reg.event.organizer == event.organizer:
                same_organizer_count += 1
        
        # Weighted combination
        category_score = same_category_count / len(past_registrations)
        organizer_score = same_organizer_count / len(past_registrations)
        
        return (category_score * 0.7) + (organizer_score * 0.3)
    
    def _calculate_time_score(self, event, student_id):
        """Calculate score based on time availability"""
        event_datetime = datetime.combine(event.date, event.time)
        event_duration = 60  # Default 1 hour
        
        if event.end_time:
            event_end = datetime.combine(event.date, event.end_time)
            event_duration = (event_end - event_datetime).seconds // 60
        
        is_free, reason, _ = self.analyzer.is_student_free(
            student_id, event_datetime, event_duration
        )
        
        return 1.0 if is_free else 0.0
    
    def _calculate_popularity_score(self, event):
        """Calculate score based on event popularity"""
        if event.capacity and event.capacity > 0:
            registration_rate = event.registered_count / event.capacity
            return min(registration_rate * 1.5, 1.0)  # Boost popular events
        return 0.5
    
    def _calculate_category_match_score(self, event, student):
        """Calculate score based on student's department and year"""
        score = 0.5
        
        # Match with department
        if student.department:
            if event.category == 'Workshop' and 'CS' in student.department:
                score += 0.2
            elif event.category == 'Placement' and student.year in ['3rd Year', '4th Year']:
                score += 0.3
        
        # Match with year
        if student.year:
            if event.category == 'Internship' and student.year in ['2nd Year', '3rd Year']:
                score += 0.2
        
        return min(score, 1.0)
    
    def get_similar_events(self, event_id, limit=5):
        """
        Find events similar to a given event using content-based filtering
        """
        target_event = Event.query.get(event_id)
        if not target_event:
            return []
        
        all_events = Event.query.filter(Event.id != event_id).all()
        
        if not all_events:
            return []
        
        # Prepare event texts
        event_texts = [f"{e.title} {e.description or ''} {e.category}" for e in all_events]
        target_text = f"{target_event.title} {target_event.description or ''} {target_event.category}"
        
        # Vectorize
        all_texts = [target_text] + event_texts
        tfidf_matrix = self.vectorizer.fit_transform(all_texts)
        
        # Calculate similarities
        similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
        
        # Get top similar events
        similar_indices = similarities.argsort()[-limit:][::-1]
        
        result = []
        for i in similar_indices:
            if similarities[i] > 0.1:
                result.append({
                    'event': all_events[i],
                    'similarity': similarities[i]
                })
        
        return result
    
    def get_timetable_based_recommendations(self, student_id, limit=10):
        """
        Get recommendations specifically based on timetable availability
        """
        student = Student.query.get(student_id)
        if not student:
            return []
        
        # Get optimal time slots
        optimal_slots = self.analyzer.get_optimal_event_times(student_id, 60, 14)
        
        # Get events that fit into these slots
        recommendations = []
        for slot in optimal_slots:
            # Find events on that date that fit into the time slot
            events_on_date = Event.query.filter(
                Event.date == slot['date'],
                Event.time >= slot['start'].time(),
                Event.time <= slot['end'].time()
            ).all()
            
            for event in events_on_date:
                recommendations.append({
                    'event': event,
                    'slot': slot,
                    'reason': f"Free on {slot['date_str']} from {slot['start_str']} to {slot['end_str']}"
                })
        
        # Remove duplicates and sort
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec['event'].id not in seen:
                seen.add(rec['event'].id)
                unique_recommendations.append(rec)
        
        return unique_recommendations[:limit]
    
    def get_ai_event_description(self, event):
        """Generate enhanced event description using AI"""
        categories_desc = {
            'Workshop': "Hands-on learning session where you'll gain practical skills",
            'Seminar': "Expert-led knowledge sharing session on latest industry trends",
            'Hackathon': "Exciting coding competition to showcase your programming skills",
            'Cultural': "Vibrant celebration of arts, music, and cultural activities",
            'Technical': "Deep dive into technical concepts with practical demonstrations",
            'Sports': "Physical activities and competitive sports events",
            'Internship': "Opportunity to gain industry experience and learn from professionals",
            'Placement': "Career guidance and preparation for campus placements",
            'Guest Lecture': "Insightful talk by industry experts and alumni",
            'Competition': "Challenging contests to test your skills"
        }
        
        category_desc = categories_desc.get(event.category, "Educational and engaging campus event")
        
        # Generate personalized description
        generated_desc = f"""🎯 {event.title}

📚 {category_desc}

📅 Date: {event.date.strftime('%A, %B %d, %Y')}
⏰ Time: {event.time.strftime('%I:%M %p')}
📍 Location: {event.location or 'To be announced'}

✨ Benefits of attending:
• Earn {event.points_awarded or 10} points
• Network with peers and professionals
• Enhance your skills
• Get participation certificate

💡 Why attend? This event offers a great opportunity to learn, grow, and connect with like-minded individuals. Don't miss out!

🔔 Register now to secure your spot!"""
        
        return generated_desc