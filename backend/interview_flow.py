import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from config import InterviewConfig, LLMPrompts

class InterviewSession:
    """Manages the state and flow of an interview session"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.start_time = None
        self.current_state = InterviewConfig.INTERVIEW_STATES["IDLE"]
        self.current_question_index = 0
        self.conversation_history = []
        self.candidate_responses = []
        self.interview_metrics = {
            "total_questions": len(InterviewConfig.INTERVIEW_QUESTIONS),
            "questions_asked": 0,
            "total_duration": 0,
            "average_response_time": 0
        }
    
    def start_interview(self) -> Dict[str, Any]:
        """Start a new interview session"""
        self.start_time = datetime.now()
        self.current_state = InterviewConfig.INTERVIEW_STATES["ACTIVE"]
        self.current_question_index = 0
        
        return {
            "status": "started",
            "message": "Interview started successfully",
            "first_question": InterviewConfig.INTERVIEW_QUESTIONS[0],
            "session_id": self.session_id
        }
    
    def pause_interview(self) -> Dict[str, Any]:
        """Pause the current interview"""
        if self.current_state == InterviewConfig.INTERVIEW_STATES["ACTIVE"]:
            self.current_state = InterviewConfig.INTERVIEW_STATES["PAUSED"]
            return {"status": "paused", "message": "Interview paused"}
        return {"status": "error", "message": "Cannot pause interview in current state"}
    
    def resume_interview(self) -> Dict[str, Any]:
        """Resume a paused interview"""
        if self.current_state == InterviewConfig.INTERVIEW_STATES["PAUSED"]:
            self.current_state = InterviewConfig.INTERVIEW_STATES["ACTIVE"]
            return {"status": "resumed", "message": "Interview resumed"}
        return {"status": "error", "message": "Cannot resume interview in current state"}
    
    def end_interview(self) -> Dict[str, Any]:
        """End the interview session"""
        if self.start_time:
            duration = (datetime.now() - self.start_time).total_seconds()
            self.interview_metrics["total_duration"] = duration
        
        self.current_state = InterviewConfig.INTERVIEW_STATES["COMPLETED"]
        
        return {
            "status": "completed",
            "message": "Interview completed",
            "metrics": self.interview_metrics,
            "session_id": self.session_id
        }
    
    def get_current_question(self) -> Optional[str]:
        """Get the current question to ask"""
        if (self.current_state == InterviewConfig.INTERVIEW_STATES["ACTIVE"] and 
            self.current_question_index < len(InterviewConfig.INTERVIEW_QUESTIONS)):
            return InterviewConfig.INTERVIEW_QUESTIONS[self.current_question_index]
        return None
    
    def process_candidate_response(self, response: str, response_time: float) -> Dict[str, Any]:
        """Process a candidate's response and determine next action"""
        if self.current_state != InterviewConfig.INTERVIEW_STATES["ACTIVE"]:
            return {"status": "error", "message": "Interview not active"}
        
        # Store the response
        self.candidate_responses.append({
            "question_index": self.current_question_index,
            "response": response,
            "response_time": response_time,
            "timestamp": datetime.now().isoformat()
        })
        
        # Add to conversation history
        self.conversation_history.append({
            "role": "candidate",
            "content": response,
            "timestamp": datetime.now().isoformat()
        })
        
        # Move to next question
        self.current_question_index += 1
        self.interview_metrics["questions_asked"] += 1
        
        # Check if interview is complete
        if self.current_question_index >= len(InterviewConfig.INTERVIEW_QUESTIONS):
            return self.end_interview()
        
        # Get next question
        next_question = InterviewConfig.INTERVIEW_QUESTIONS[self.current_question_index]
        
        return {
            "status": "response_processed",
            "message": "Response processed successfully",
            "next_question": next_question,
            "questions_remaining": len(InterviewConfig.INTERVIEW_QUESTIONS) - self.current_question_index,
            "progress": f"{self.current_question_index}/{len(InterviewConfig.INTERVIEW_QUESTIONS)}"
        }
    
    def get_interview_status(self) -> Dict[str, Any]:
        """Get current interview status"""
        return {
            "session_id": self.session_id,
            "state": self.current_state,
            "current_question_index": self.current_question_index,
            "questions_remaining": len(InterviewConfig.INTERVIEW_QUESTIONS) - self.current_question_index,
            "progress": f"{self.current_question_index}/{len(InterviewConfig.INTERVIEW_QUESTIONS)}",
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "metrics": self.interview_metrics
        }
    
    def get_conversation_summary(self) -> str:
        """Generate a summary of the conversation for LLM context"""
        if not self.conversation_history:
            return "No conversation yet."
        
        summary = "Interview Conversation Summary:\n"
        for entry in self.conversation_history[-5:]:  # Last 5 exchanges
            role = "Interviewer" if entry["role"] == "assistant" else "Candidate"
            summary += f"{role}: {entry['content']}\n"
        
        return summary

class InterviewFlowManager:
    """Manages multiple interview sessions"""
    
    def __init__(self):
        self.active_sessions: Dict[str, InterviewSession] = {}
        self.session_counter = 0
    
    def create_session(self) -> str:
        """Create a new interview session"""
        self.session_counter += 1
        session_id = f"interview_{self.session_counter}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        session = InterviewSession(session_id)
        self.active_sessions[session_id] = session
        
        return session_id
    
    def get_session(self, session_id: str) -> Optional[InterviewSession]:
        """Get an interview session by ID"""
        return self.active_sessions.get(session_id)
    
    def end_session(self, session_id: str) -> Dict[str, Any]:
        """End an interview session"""
        session = self.get_session(session_id)
        if session:
            result = session.end_interview()
            # Keep session data for a while before cleanup
            return result
        return {"status": "error", "message": "Session not found"}
    
    def cleanup_old_sessions(self, max_age_hours: int = 24):
        """Clean up old completed sessions"""
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        sessions_to_remove = []
        for session_id, session in self.active_sessions.items():
            if (session.current_state == InterviewConfig.INTERVIEW_STATES["COMPLETED"] and 
                session.start_time and session.start_time < cutoff_time):
                sessions_to_remove.append(session_id)
        
        for session_id in sessions_to_remove:
            del self.active_sessions[session_id]
    
    def get_all_sessions_status(self) -> Dict[str, Any]:
        """Get status of all active sessions"""
        return {
            "total_sessions": len(self.active_sessions),
            "active_sessions": len([s for s in self.active_sessions.values() 
                                  if s.current_state == InterviewConfig.INTERVIEW_STATES["ACTIVE"]]),
            "paused_sessions": len([s for s in self.active_sessions.values() 
                                   if s.current_state == InterviewConfig.INTERVIEW_STATES["PAUSED"]]),
            "completed_sessions": len([s for s in self.active_sessions.values() 
                                      if s.current_state == InterviewConfig.INTERVIEW_STATES["COMPLETED"]])
        }
