import asyncio
import json
import logging
import os
from typing import Dict, Any, Optional
from datetime import datetime

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Pipecat imports - using available services
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.services.openai import OpenAILLMService
from pipecat.services.elevenlabs import ElevenLabsTTSService
from pipecat.services.azure import AzureSTTService
from pipecat.transports.websocket import WebsocketTransport

from config import InterviewConfig, LLMPrompts
from interview_flow import InterviewFlowManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(title="Pipecat AI Interview Agent", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this to your frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize interview flow manager
interview_manager = InterviewFlowManager()

# Store active connections
active_connections: Dict[str, WebSocket] = {}

class InterviewPipeline:
    """Manages the Pipecat pipeline for interview conversations"""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.pipeline: Optional[Pipeline] = None
        self.runner: Optional[PipelineRunner] = None
        self.is_running = False
        
    async def create_pipeline(self, websocket: WebSocket):
        """Create and configure the Pipecat pipeline"""
        try:
            # Initialize Pipecat services
            llm_service = OpenAILLMService(
                api_key=InterviewConfig.OPENAI_API_KEY,
                model=InterviewConfig.OPENAI_MODEL,
                temperature=InterviewConfig.OPENAI_TEMPERATURE,
                max_tokens=InterviewConfig.OPENAI_MAX_TOKENS,
                system_prompt=LLMPrompts.SYSTEM_PROMPT
            )
            
            # For POC, using Azure STT (you can replace with other services)
            stt_service = AzureSTTService(
                api_key=os.getenv("AZURE_SPEECH_KEY", ""),
                region=os.getenv("AZURE_SPEECH_REGION", "eastus")
            )
            
            # For POC, using ElevenLabs TTS (you can replace with other services)
            tts_service = ElevenLabsTTSService(
                api_key=os.getenv("ELEVENLABS_API_KEY", ""),
                voice_id="21m00Tcm4TlvDq8ikWAM"  # Default voice
            )
            
            # Create transport
            transport = WebsocketTransport(websocket)
            
            # Create pipeline: STT -> LLM -> TTS
            self.pipeline = Pipeline([
                transport.input(),
                stt_service,
                llm_service,
                tts_service,
                transport.output()
            ])
            
            # Create runner
            self.runner = PipelineRunner(self.pipeline)
            
            logger.info(f"Pipeline created for session {self.session_id}")
            
        except Exception as e:
            logger.error(f"Error creating pipeline: {e}")
            raise
    
    async def start_pipeline(self):
        """Start the pipeline"""
        if self.pipeline and self.runner and not self.is_running:
            try:
                await self.runner.run()
                self.is_running = True
                logger.info(f"Pipeline started for session {self.session_id}")
            except Exception as e:
                logger.error(f"Error starting pipeline: {e}")
                raise
    
    async def stop_pipeline(self):
        """Stop the pipeline"""
        if self.runner and self.is_running:
            try:
                await self.runner.stop()
                self.is_running = False
                logger.info(f"Pipeline stopped for session {self.session_id}")
            except Exception as e:
                logger.error(f"Error stopping pipeline: {e}")
                raise

# Store active pipelines
active_pipelines: Dict[str, InterviewPipeline] = {}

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
    
    # Stop pipeline if running
    if session_id in active_pipelines:
        pipeline = active_pipelines[session_id]
        await pipeline.stop_pipeline()
        del active_pipelines[session_id]
    
    result = session.end_interview()
    return result

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time interview communication"""
    await websocket.accept()
    
    # Store connection
    active_connections[session_id] = websocket
    
    # Create pipeline for this session
    pipeline = InterviewPipeline(session_id)
    active_pipelines[session_id] = pipeline
    
    try:
        # Create and start pipeline
        await pipeline.create_pipeline(websocket)
        await pipeline.start_pipeline()
        
        # Send initial message
        await websocket.send_text(json.dumps({
            "type": "connection_established",
            "session_id": session_id,
            "message": "Connected to interview pipeline"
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
        if session_id in active_pipelines:
            pipeline = active_pipelines[session_id]
            await pipeline.stop_pipeline()
            del active_pipelines[session_id]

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
    
    elif message_type == "candidate_response":
        session = interview_manager.get_session(session_id)
        if session:
            response = message.get("response", "")
            response_time = message.get("response_time", 0)
            result = session.process_candidate_response(response, response_time)
            await websocket.send_text(json.dumps({
                "type": "response_processed",
                "data": result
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

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    logger.info("Starting Pipecat AI Interview Agent...")
    
    # Check required environment variables
    if not InterviewConfig.OPENAI_API_KEY:
        logger.warning("OPENAI_API_KEY not set. LLM functionality will not work.")
    
    # Start cleanup task
    asyncio.create_task(cleanup_task())

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down Pipecat AI Interview Agent...")
    
    # Stop all active pipelines
    for pipeline in active_pipelines.values():
        await pipeline.stop_pipeline()

async def cleanup_task():
    """Periodic cleanup task"""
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
            "app:app",
            host=InterviewConfig.PIPECAT_SERVER_HOST,
            port=InterviewConfig.PIPECAT_SERVER_PORT,
            reload=True,
            log_level="info"
        )
    else:
        logger.info("Running in production mode")
        # In production, use gunicorn or similar
        pass
