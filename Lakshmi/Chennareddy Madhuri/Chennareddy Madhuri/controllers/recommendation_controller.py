from flask import render_template, jsonify
from flask_login import login_required, current_user
from ai_modules.recommendation_engine import RecommendationEngine

class RecommendationController:
    
    def __init__(self):
        self.recommendation_engine = RecommendationEngine()
    
    @login_required
    def get_recommendations(self):
        recommendations = self.recommendation_engine.get_personalized_recommendations(
            current_user.id, limit=10
        )
        return render_template('recommendations.html', recommendations=recommendations)
    
    @login_required
    def get_timetable_recommendations(self):
        recommendations = self.recommendation_engine.get_timetable_based_recommendations(
            current_user.id, limit=10
        )
        return jsonify([{
            'event': rec['event'].to_dict(),
            'slot': rec['slot']
        } for rec in recommendations])
    
    @login_required
    def get_interest_based(self):
        recommendations = self.recommendation_engine.get_personalized_recommendations(
            current_user.id, limit=10
        )
        return jsonify([event.to_dict() for event in recommendations])