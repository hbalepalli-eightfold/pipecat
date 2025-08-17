# Pipecat AI Interview Agent POC

A real-time voice AI interview agent built with Pipecat framework, featuring speech-to-text, LLM processing, and text-to-speech capabilities.

## Features

- 🎤 Real-time voice conversation with AI interviewer
- 🧠 Intelligent interview responses using LLM
- 🔊 Natural speech synthesis and recognition
- 💬 Structured interview flow management
- 🌐 Web-based interface with React frontend
- ⚡ Ultra-low latency (<800ms) voice interactions

## Architecture

- **Backend**: Python + Pipecat AI framework
- **Frontend**: React + Official Pipecat React SDK
- **AI Pipeline**: STT → LLM → TTS
- **Communication**: WebSocket + Pipecat client for real-time audio streaming

## Quick Start

### Prerequisites

- Python 3.8+
- Node.js 16+
- OpenAI API key (for LLM)

### Backend Setup

```bash
cd backend
pip install -r requirements_fastapi.txt
export OPENAI_API_KEY="your-api-key"
python app_simple.py
```

### Frontend Setup

```bash
cd frontend
npm install
npm start
```

### Usage

1. Open http://localhost:3000 in your browser
2. Click "Start Interview" to begin
3. Speak naturally with the AI interviewer
4. Use controls to pause/resume/end the interview

## Project Structure

```
├── backend/                 # Python Pipecat backend
├── frontend/               # React frontend with Pipecat SDK
├── README.md               # This file
└── docker-compose.yml      # Optional deployment
```

## Configuration

Edit `backend/config.py` to customize:

- Interview questions and flow
- LLM model settings
- Audio processing parameters
- Interview duration and structure
