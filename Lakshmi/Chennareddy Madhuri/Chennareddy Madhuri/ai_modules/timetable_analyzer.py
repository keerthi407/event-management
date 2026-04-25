from datetime import datetime, time, timedelta
from models.timetable_model import Timetable

class TimetableAnalyzer:
    
    @staticmethod
    def get_free_slots(student_id, target_date=None):
        """Get free time slots for a student"""
        if not target_date:
            target_date = datetime.now().date()
        
        day_name = target_date.strftime('%A')
        
        busy_slots = Timetable.query.filter_by(
            student_id=student_id,
            day=day_name
        ).order_by(Timetable.start_time).all()
        
        campus_start = time(8, 0)
        campus_end = time(20, 0)
        
        free_slots = []
        current_time = datetime.combine(target_date, campus_start)
        
        busy_periods = []
        for slot in busy_slots:
            start_dt = datetime.combine(target_date, slot.start_time)
            end_dt = datetime.combine(target_date, slot.end_time)
            busy_periods.append((start_dt, end_dt))
        
        if not busy_periods:
            start_dt = datetime.combine(target_date, campus_start)
            end_dt = datetime.combine(target_date, campus_end)
            if (end_dt - start_dt).seconds // 60 >= 30:
                free_slots.append({
                    'start': start_dt,
                    'end': end_dt,
                    'duration': (end_dt - start_dt).seconds // 60,
                    'start_str': start_dt.strftime('%I:%M %p'),
                    'end_str': end_dt.strftime('%I:%M %p')
                })
            return free_slots
        
        current_time = datetime.combine(target_date, campus_start)
        
        for busy_start, busy_end in busy_periods:
            if busy_start > current_time:
                duration = (busy_start - current_time).seconds // 60
                if duration >= 30:
                    free_slots.append({
                        'start': current_time,
                        'end': busy_start,
                        'duration': duration,
                        'start_str': current_time.strftime('%I:%M %p'),
                        'end_str': busy_start.strftime('%I:%M %p')
                    })
            current_time = max(current_time, busy_end)
        
        end_of_day = datetime.combine(target_date, campus_end)
        if current_time < end_of_day:
            duration = (end_of_day - current_time).seconds // 60
            if duration >= 30:
                free_slots.append({
                    'start': current_time,
                    'end': end_of_day,
                    'duration': duration,
                    'start_str': current_time.strftime('%I:%M %p'),
                    'end_str': end_of_day.strftime('%I:%M %p')
                })
        
        return free_slots
    
    @staticmethod
    def is_student_free(student_id, event_datetime, event_duration_minutes):
        """Check if student is free during event"""
        day_name = event_datetime.strftime('%A')
        
        busy_slots = Timetable.query.filter_by(
            student_id=student_id,
            day=day_name
        ).all()
        
        event_end = event_datetime + timedelta(minutes=event_duration_minutes)
        
        for slot in busy_slots:
            slot_start = datetime.combine(event_datetime.date(), slot.start_time)
            slot_end = datetime.combine(event_datetime.date(), slot.end_time)
            
            if event_datetime < slot_end and event_end > slot_start:
                return False, f"Busy with {slot.subject}", slot
        
        return True, "Free", None
    
    @staticmethod
    def analyze_attendance_pattern(student_id):
        """Analyze student's attendance pattern"""
        timetable_entries = Timetable.query.filter_by(student_id=student_id).all()
        
        day_patterns = {}
        for entry in timetable_entries:
            if entry.day not in day_patterns:
                day_patterns[entry.day] = []
            day_patterns[entry.day].append(entry)
        
        busyness_score = {}
        for day, entries in day_patterns.items():
            total_class_minutes = sum(entry.get_duration_minutes() for entry in entries)
            busyness_score[day] = total_class_minutes
        
        if busyness_score:
            freest_day = min(busyness_score, key=busyness_score.get)
            busiest_day = max(busyness_score, key=busyness_score.get)
        else:
            freest_day = busiest_day = None
        
        return {
            'day_patterns': day_patterns,
            'busyness_scores': busyness_score,
            'freest_day': freest_day,
            'busiest_day': busiest_day,
            'total_classes': len(timetable_entries)
        }