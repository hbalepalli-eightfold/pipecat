import asyncio
import json
import logging
import os
import base64
from typing import Dict, Any, Optional
from datetime import datetime
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from openai import OpenAI

from config import InterviewConfig, LLMPrompts
from interview_flow import InterviewFlowManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def process_audio_with_stt(audio_data: str, audio_format: str = "wav") -> str:
    """Process audio data with real speech-to-text service"""
    
    if InterviewConfig.USE_REAL_STT:
        try:
            if InterviewConfig.STT_SERVICE == "openai" and InterviewConfig.OPENAI_API_KEY:
                # Use OpenAI Whisper for STT
                client = OpenAI(api_key=InterviewConfig.OPENAI_API_KEY)
                
                # Decode base64 audio data
                audio_bytes = base64.b64decode(audio_data)
                
                # Create temporary file for audio
                temp_audio_path = f"temp_audio_{datetime.now().timestamp()}.{audio_format}"
                with open(temp_audio_path, "wb") as f:
                    f.write(audio_bytes)
                
                try:
                    # Use OpenAI Whisper API
                    with open(temp_audio_path, "rb") as audio_file:
                        transcript = client.audio.transcriptions.create(
                            model="whisper-1",
                            file=audio_file
                        )
                    
                    logger.info(f"Whisper transcript: {transcript.text}")
                    return transcript.text
                finally:
                    # Clean up temporary file
                    if os.path.exists(temp_audio_path):
                        os.remove(temp_audio_path)
            
            else:
                logger.warning(f"STT service {InterviewConfig.STT_SERVICE} not configured or API key missing")
                return "STT service not configured"
                
        except Exception as e:
            logger.error(f"Error in real STT service: {e}")
            # Fall back to simulated STT
    
    # Simulated STT (fallback)
    logger.info("Using simulated speech-to-text")
    return "Hello, I'm excited about this opportunity and I have experience in software development."

# Lifespan context manager for FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting Pipecat AI Interview Agent...")
    
    # Check required environment variables
    if not InterviewConfig.OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY not set. LLM functionality will not work.")
    
    # Start cleanup task
    cleanup_task = asyncio.create_task(cleanup_task_worker())
    
    yield
    
    # Shutdown
    logger.info("Shutting down Pipecat AI Interview Agent...")
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Pipecat AI Interview Agent", 
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize interview flow manager
interview_manager = InterviewFlowManager()

# Store active connections
active_connections: Dict[str, WebSocket] = {}

# Initialize OpenAI client
openai_client = None
if InterviewConfig.OPENAI_API_KEY:
    openai_client = OpenAI(api_key=InterviewConfig.OPENAI_API_KEY)

class SimpleInterviewService:
    """Simplified interview service for POC"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.is_active = False
        
    async def process_text_response(self, user_text: str) -> str:
        """Process user text response and generate AI reply"""
        try:
            if not InterviewConfig.OPENAI_API_KEY:
                return "I'm sorry, but I don't have access to AI processing right now. Please check your OpenAI API key configuration."
            
            # Get conversation context
            session = interview_manager.get_session(self.session_id)
            if not session:
                return "Session not found. Please restart the interview."
            
            conversation_summary = session.get_conversation_summary()
            
            # Create prompt for OpenAI
            prompt = f"""
            {LLMPrompts.SYSTEM_PROMPT}
            
            {LLMPrompts.INTERVIEW_CONTEXT.format(
                conversation_history=conversation_summary,
                current_question=session.get_current_question() or "No current question",
                candidate_response=user_text
            )}
            
            Please provide a natural, conversational response as the AI interviewer.
            """
            
            # Call OpenAI
            if not openai_client:
                return "OpenAI client not initialized. Please check your API key."
                
            response = openai_client.chat.completions.create(
                model=InterviewConfig.OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": LLMPrompts.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=InterviewConfig.OPENAI_TEMPERATURE,
                max_tokens=InterviewConfig.OPENAI_MAX_TOKENS
            )
            
            ai_response = response.choices[0].message.content.strip()
            return ai_response
            
        except Exception as e:
            logger.error(f"Error processing response: {e}")
            return "I'm sorry, I encountered an error processing your response. Please try again."

# Store active interview services
active_services: Dict[str, SimpleInterviewService] = {}

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Pipecat AI Interview Agent API", "status": "running"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/sessions")
async def get_sessions():
    """Get all interview sessions status"""
    return interview_manager.get_all_sessions_status()

@app.post("/sessions")
async def create_session():
    """Create a new interview session"""
    try:
        session_id = interview_manager.create_session()
        return {"session_id": session_id, "status": "created"}
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sessions/{session_id}")
async def get_session_status(session_id: str):
    """Get interview session status"""
    session = interview_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return session.get_interview_status()

@app.post("/sessions/{session_id}/start")
async def start_interview(session_id: str):
    """Start an interview session"""
    session = interview_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    result = session.start_interview()
    return result

@app.post("/sessions/{session_id}/pause")
async def pause_interview(session_id: str):
    """Pause an interview session"""
    session = interview_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    result = session.pause_interview()
    return result

@app.post("/sessions/{session_id}/resume")
async def resume_interview(session_id: str):
    """Resume a paused interview session"""
    session = interview_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    result = session.resume_interview()
    return result

@app.post("/sessions/{session_id}/end")
async def end_interview(session_id: str):
    """End an interview session"""
    session = interview_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Stop service if running
    if session_id in active_services:
        del active_services[session_id]
    
    result = session.end_interview()
    return result

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time interview communication"""
    await websocket.accept()
    
    # Store connection
    active_connections[session_id] = websocket
    
    # Create interview service for this session
    service = SimpleInterviewService(session_id)
    active_services[session_id] = service
    
    try:
        # Send initial message
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "session_id": session_id,
            "message": "Connected to interview service"
        }))
        
        # Keep connection alive and handle messages
        while True:
            try:
                # Receive message from client
                data = await websocket.receive_text()
                message = json.loads(data)
                
                # Handle different message types
                await handle_websocket_message(session_id, message, websocket)
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket disconnected for session {session_id}")
                break
            except Exception as e:
                logger.error(f"Error handling WebSocket message: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Error processing message: {str(e)}"
                }))
    
    except Exception as e:
        logger.error(f"Error in WebSocket connection: {e}")
        await websocket.send_text(json.dumps({
            "type": "error",
            "message": f"Connection error: {str(e)}"
        }))
    
    finally:
        # Cleanup
        if session_id in active_connections:
            del active_connections[session_id]
        if session_id in active_services:
            del active_services[session_id]

async def handle_websocket_message(session_id: str, message: Dict[str, Any], websocket: WebSocket):
    """Handle incoming WebSocket messages"""
    message_type = message.get("type")
    
    if message_type == "start_interview":
        session = interview_manager.get_session(session_id)
        if session:
            result = session.start_interview()
            await websocket.send_text(json.dumps({
                "type": "interview_started",
                "data": result
            }))
    
    elif message_type == "text_response":
        # Handle text responses (for POC without voice)
        session = interview_manager.get_session(session_id)
        if session:
            user_text = message.get("text", "")
            
            # Process with AI
            service = active_services.get(session_id)
            if service:
                ai_response = await service.process_text_response(user_text)
                
                # Add to conversation history
                session.conversation_history.append({
                    "role": "user",
                    "content": user_text,
                    "timestamp": datetime.now().isoformat()
                })
                
                session.conversation_history.append({
                    "role": "assistant",
                    "content": ai_response,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Process the response
                result = session.process_candidate_response(user_text, 0)
                
                await websocket.send_text(json.dumps({
                    "type": "response_processed",
                    "data": result,
                    "ai_response": ai_response
                }))
    
    elif message_type == "audio_response":
        # Handle audio responses with real speech-to-text processing
        session = interview_manager.get_session(session_id)
        if session:
            audio_data = message.get("audio_data")
            audio_format = message.get("audio_format", "wav")
            audio_size = message.get("audio_size", 0)
            
            logger.info(f"Received audio response, size: {audio_size} bytes, format: {audio_format}")
            
            try:
                # Process audio with speech-to-text
                transcript = await process_audio_with_stt(audio_data, audio_format)
                
                logger.info(f"Speech-to-text transcript: {transcript}")
                
                # Process with AI using the actual transcript
                service = active_services.get(session_id)
                if service:
                    ai_response = await service.process_text_response(transcript)
                    
                    # Add to conversation history
                    session.conversation_history.append({
                        "role": "user",
                        "content": transcript,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    session.conversation_history.append({
                        "role": "assistant",
                        "content": ai_response,
                        "timestamp": datetime.now().isoformat()
                    })
                    
                    # Send transcript and AI response back
                    await websocket.send_text(json.dumps({
                        "type": "audio_response",
                        "transcript": transcript,
                        "ai_response": ai_response,
                        "audio_processed": True,
                        "stt_confidence": 0.95  # Simulated confidence score
                    }))
                else:
                    await websocket.send_text(json.dumps({
                        "type": "error",
                        "message": "Interview service not available"
                    }))
                    
            except Exception as e:
                logger.error(f"Error processing audio: {e}")
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "message": f"Error processing audio: {str(e)}"
                }))
    
    elif message_type == "control":
        action = message.get("action")
        session = interview_manager.get_session(session_id)
        
        if action == "pause" and session:
            result = session.pause_interview()
            await websocket.send_text(json.dumps({
                "type": "interview_paused",
                "data": result
            }))
        elif action == "resume" and session:
            result = session.resume_interview()
            await websocket.send_text(json.dumps({
                "type": "interview_resumed",
                "data": result
            }))
        elif action == "end" and session:
            result = session.end_interview()
            await websocket.send_text(json.dumps({
                "type": "interview_ended",
                "data": result
            }))



async def cleanup_task_worker():
    """Periodic cleanup task worker"""
    while True:
        try:
            await asyncio.sleep(3600)  # Run every hour
            interview_manager.cleanup_old_sessions()
            logger.info("Cleaned up old sessions")
        except Exception as e:
            logger.error(f"Error in cleanup task: {e}")

if __name__ == "__main__":
    # Check if running in development mode
    if os.getenv("ENVIRONMENT") != "production":
        logger.info("Running in development mode")
        
        # Start the server
        uvicorn.run(
            "app_simple:app",
            host=InterviewConfig.PIPECAT_SERVER_HOST,
            port=InterviewConfig.PIPECAT_SERVER_PORT,
            reload=True,
            log_level="info"
        )
    else:
        logger.info("Running in production mode")
        # In production, use gunicorn or similar
        pass
