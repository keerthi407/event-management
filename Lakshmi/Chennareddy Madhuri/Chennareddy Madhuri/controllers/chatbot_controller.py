from flask import render_template, request, jsonify
from flask_login import login_required, current_user
from ai_modules.chatbot import CampusChatbot

class ChatbotController:
    
    def __init__(self):
        self.chatbot = CampusChatbot()
    
    @login_required
    def chat_page(self):
        return render_template('chatbot.html')
    
    @login_required
    def send_message(self):
        data = request.get_json()
        message = data.get('message', '')
        
        response = self.chatbot.process_message(message, current_user.id)
        
        return jsonify({'response': response})
    
    @login_required
    def get_suggestions(self):
        suggestions = [
            "Show me upcoming events",
            "What events are today?",
            "Recommend events for me",
            "How many points do I have?",
            "When am I free?",
            "Help"
        ]
        return jsonify({'suggestions': suggestions})