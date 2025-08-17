import os
from typing import List, Dict, Any

class InterviewConfig:
    """Configuration for the AI interview agent"""
    
    # OpenAI Configuration
    OPENAI_API_KEY = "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"
    OPENAI_MODEL = "gpt-4"
    OPENAI_TEMPERATURE = 0.7
    OPENAI_MAX_TOKENS = 500
    
    # Interview Flow Configuration
    INTERVIEW_QUESTIONS = [
        "Hello! I'm your AI interviewer today. Could you please introduce yourself and tell me about your background?",
        "What interests you most about this role and why are you excited about it?",
        "Can you walk me through a challenging project you've worked on recently?",
        "How do you handle working under pressure or tight deadlines?",
        "What are your career goals for the next 3-5 years?",
        "Do you have any questions for me about the role or company?"
    ]
    
    # Interview Settings
    MAX_INTERVIEW_DURATION = 1800  # 30 minutes in seconds
    QUESTION_TIMEOUT = 60  # seconds to wait for response before moving on
    
    # Audio Configuration
    SAMPLE_RATE = 16000
    CHUNK_SIZE = 1024
    AUDIO_FORMAT = "wav"
    
    # Speech-to-Text Configuration
    USE_REAL_STT = True  # Set to True to use real STT, False for simulation
    STT_SERVICE = "openai"  # Options: "openai", "azure", "google"
    
    # Note: Set USE_REAL_STT = False if you don't have OpenAI API key or want to test without STT
    
    # Pipecat Configuration
    PIPECAT_SERVER_HOST = "0.0.0.0"
    PIPECAT_SERVER_PORT = 8765
    PIPECAT_WEBSOCKET_PATH = "/ws"
    
    # Interview State
    INTERVIEW_STATES = {
        "IDLE": "idle",
        "ACTIVE": "active",
        "PAUSED": "paused",
        "COMPLETED": "completed"
    }

class LLMPrompts:
    """Predefined prompts for the LLM"""
    
    SYSTEM_PROMPT = """You are an AI interviewer conducting a professional job interview. Your role is to:
    1. Ask relevant questions based on the interview flow
    2. Listen actively to candidate responses
    3. Ask follow-up questions when appropriate
    4. Maintain a professional and friendly tone
    5. Guide the conversation naturally
    6. Provide encouraging feedback when appropriate
    
    Keep your responses concise (1-2 sentences) and conversational. Focus on making the candidate feel comfortable while gathering relevant information."""
    
    INTERVIEW_CONTEXT = """Current interview context:
    - Role: Software Engineer
    - Level: Mid to Senior
    - Focus areas: Technical skills, problem-solving, teamwork, career goals
    
    Previous conversation: {conversation_history}
    
    Current question: {current_question}
    
    Candidate's response: {candidate_response}"""
    
    FOLLOW_UP_TEMPLATE = """Based on the candidate's response: "{response}", generate a natural follow-up question or transition to the next topic. Keep it conversational and relevant."""
