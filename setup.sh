#!/bin/bash

echo "🚀 Setting up Pipecat AI Interview Agent POC..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed. Please install Python 3.8+ and try again."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required but not installed. Please install Node.js 16+ and try again."
    exit 1
fi

# Check if npm is installed
if ! command -v npm &> /dev/null; then
    echo "❌ npm is required but not installed. Please install npm and try again."
    exit 1
fi

echo "✅ Prerequisites check passed!"

# Create virtual environment for Python
echo "🐍 Setting up Python backend..."
cd backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements_fastapi.txt
cd ..

# Install Node.js dependencies
echo "📦 Setting up React frontend..."
cd frontend
npm install
cd ..

echo "✅ Setup completed successfully!"
echo ""
echo "📋 Next steps:"
echo "1. Copy backend/env.example to backend/.env and fill in your API keys:"
echo "   - OPENAI_API_KEY (required for LLM)"
echo "   - AZURE_SPEECH_KEY (for speech-to-text)"
echo "   - ELEVENLABS_API_KEY (for text-to-speech)"
echo ""
echo "2. Start the backend server:"
echo "   cd backend"
echo "   source venv/bin/activate"
echo "   python app_simple.py"
echo ""
echo "3. In a new terminal, start the frontend:"
echo "   cd frontend"
echo "   npm install"
echo "   npm start"
echo ""
echo "4. Open http://localhost:3000 in your browser"
echo ""
echo "🎉 Happy interviewing!"
echo ""
echo "💡 Note: This POC now uses the official Pipecat React SDK!"
