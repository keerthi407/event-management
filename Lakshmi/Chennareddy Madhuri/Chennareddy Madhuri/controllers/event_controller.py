from flask import render_template, redirect, url_for, flash, session, jsonify, request
from flask_login import login_required, current_user
from models.user_model import db
from models.event_model import Event, Registration
from datetime import datetime

class EventController:
    
    def __init__(self):
        pass
    
    def list_events(self):
        events = Event.query.filter(
            Event.date >= datetime.now().date()
        ).order_by(Event.date).all()
        return render_template('events.html', events=events)
    
    def event_detail(self, event_id):
        event = Event.query.get_or_404(event_id)
        
        is_registered = False
        if current_user.is_authenticated:
            registration = Registration.query.filter_by(
                student_id=current_user.id,
                event_id=event_id
            ).first()
            is_registered = registration is not None
        
        return render_template('event_detail.html', event=event, is_registered=is_registered)
    
    @login_required
    def register_event(self, event_id):
        event = Event.query.get_or_404(event_id)
        
        if event.is_full():
            flash('This event is already full!', 'error')
            return redirect(url_for('event_detail', event_id=event_id))
        
        existing = Registration.query.filter_by(
            student_id=current_user.id,
            event_id=event_id
        ).first()
        
        if existing:
            flash('You are already registered for this event!', 'warning')
            return redirect(url_for('event_detail', event_id=event_id))
        
        registration = Registration(
            student_id=current_user.id,
            event_id=event_id,
            status='registered'
        )
        
        event.registered_count += 1
        
        db.session.add(registration)
        db.session.commit()
        
        flash(f'Successfully registered for {event.title}!', 'success')
        return redirect(url_for('dashboard'))
    
    @login_required
    def cancel_registration(self, event_id):
        registration = Registration.query.filter_by(
            student_id=current_user.id,
            event_id=event_id
        ).first_or_404()
        
        event = Event.query.get(event_id)
        
        db.session.delete(registration)
        
        if event:
            event.registered_count = max(0, event.registered_count - 1)
        
        db.session.commit()
        
        flash('Registration cancelled successfully!', 'info')
        return redirect(url_for('dashboard'))