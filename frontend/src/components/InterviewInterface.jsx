import React, { useState, useEffect, useRef, useCallback } from 'react';
import { Mic, MicOff, Pause, Play, Square, RotateCcw, MessageSquare, Send } from 'lucide-react';
import axios from 'axios';

const InterviewInterface = ({ sessionId, onSessionEnd, isConnected }) => {
  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [currentQuestion, setCurrentQuestion] = useState('');
  const [conversation, setConversation] = useState([]);
  const [interviewStatus, setInterviewStatus] = useState('idle');
  const [progress, setProgress] = useState({ current: 0, total: 6 });
  const [error, setError] = useState(null);
  const [textInput, setTextInput] = useState('');
  const [isWebSocketConnected, setIsWebSocketConnected] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState('connecting'); // 'connecting', 'connected', 'error'
  
  const websocketRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  
  // Use RTVI client hook
  // const client = useRTVIClient(); // This line is removed

    const handleWebSocketMessage = useCallback((message) => {
    console.log('Received WebSocket message:', message); // Add logging
    
    switch (message.type) {
      case 'connection_established':
        console.log('Connection established:', message.message);
        setIsWebSocketConnected(true);
        setConnectionStatus('connected');
        setError(null); // Clear any connection errors
        // Automatically start the interview once connected
        setTimeout(() => {
          startInterview();
        }, 200);
        break;
        
      case 'interview_started':
        setInterviewStatus('active');
        setCurrentQuestion(message.data.first_question);
        setProgress({ current: 1, total: 6 });
        break;
        
      case 'response_processed':
        if (message.data.status === 'response_processed') {
          setCurrentQuestion(message.data.next_question);
          setProgress({ 
            current: message.data.progress.split('/')[0], 
            total: message.data.progress.split('/')[1] 
          });
        } else if (message.data.status === 'completed') {
          setInterviewStatus('completed');
          setProgress({ current: 6, total: 6 });
        }
        
        // Handle AI response if present
        if (message.ai_response) {
          setConversation(prev => [...prev, {
            role: 'assistant',
            content: message.ai_response,
            timestamp: new Date().toLocaleTimeString()
          }]);
        }
        break;
        
      case 'interview_paused':
        setIsPaused(true);
        setInterviewStatus('paused');
        break;
        
      case 'interview_resumed':
        setIsPaused(false);
        setInterviewStatus('active');
        break;
        
      case 'interview_ended':
        setInterviewStatus('completed');
        break;
        
      case 'audio_response':
        console.log('Audio response received:', message);
        // Handle audio response from backend
        if (message.transcript) {
          // Update the last user message to show the actual transcript
          setConversation(prev => {
            const newConversation = [...prev];
            const lastMessage = newConversation[newConversation.length - 1];
            if (lastMessage && lastMessage.content.includes('🎤 [Audio recorded')) {
              lastMessage.content = `🎤 "${message.transcript}"`;
            }
            return newConversation;
          });
        }
        
        if (message.ai_response) {
          setConversation(prev => [...prev, {
            role: 'assistant',
            content: message.ai_response,
            timestamp: new Date().toLocaleTimeString()
          }]);
        }
        break;
        
      case 'error':
        setError(message.message);
        break;
        
      default:
        console.log('Unknown message type:', message.type);
    }
  }, []);
  
  const startInterview = useCallback(async () => {
    try {
      // Send start interview message via WebSocket instead of HTTP
      if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
        websocketRef.current.send(JSON.stringify({
          type: 'start_interview'
        }));
      } else {
        console.log('WebSocket not ready, waiting...');
        // Wait for WebSocket to be ready
        setTimeout(() => {
          if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
            websocketRef.current.send(JSON.stringify({
              type: 'start_interview'
            }));
          }
        }, 500);
      }
    } catch (err) {
      console.error('Error starting interview:', err);
      setError('Failed to start interview');
    }
  }, []);
  
  const initializeWebSocket = useCallback(() => {
    const ws = new WebSocket(`ws://localhost:8765/ws/${sessionId}`);
    
    ws.onopen = () => {
      console.log('WebSocket connected');
      setError(null); // Clear any previous errors
      setIsWebSocketConnected(true);
      setConnectionStatus('connected');
    };
    
    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      handleWebSocketMessage(message);
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setError('Connection error. Please try again.');
      setIsWebSocketConnected(false);
      setConnectionStatus('error');
    };
    
    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setIsWebSocketConnected(false);
      setConnectionStatus('error');
    };
    
    websocketRef.current = ws;
  }, [sessionId, handleWebSocketMessage]);

  useEffect(() => {
    // Initialize WebSocket first
    initializeWebSocket();
    
    // Don't call startInterview immediately - let WebSocket handle it
    // after connection is established
    
    return () => {
      if (websocketRef.current) {
        websocketRef.current.close();
      }
    };
  }, [sessionId, initializeWebSocket]);

  const startRecording = async () => {
    try {
      console.log('Starting real audio recording...');
      
      // Get microphone access
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      
      // Create MediaRecorder
      const mediaRecorder = new MediaRecorder(stream);
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];
      
      // Handle audio data
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };
      
      // Handle recording stop
      mediaRecorder.onstop = async () => {
        console.log('Recording stopped, processing audio...');
        
        // Create audio blob
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/wav' });
        
        // Send actual audio data to backend for speech-to-text processing
        if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
          // Convert audio blob to base64 for WebSocket transmission
          const reader = new FileReader();
          reader.onload = () => {
            const base64Audio = reader.result.split(',')[1]; // Remove data:audio/wav;base64, prefix
            
            websocketRef.current.send(JSON.stringify({
              type: 'audio_response',
              audio_data: base64Audio,
              audio_format: 'wav',
              audio_size: audioBlob.size
            }));
          };
          reader.readAsDataURL(audioBlob);
        }
        
        // Add to conversation with processing status
        setConversation(prev => [...prev, {
          role: 'user',
          content: '🎤 [Audio recorded - ' + Math.round(audioBlob.size / 1024) + ' KB] - Processing speech-to-text...',
          timestamp: new Date().toLocaleTimeString()
        }]);
        
        // Stop all tracks
        stream.getTracks().forEach(track => track.stop());
      };
      
      // Start recording
      mediaRecorder.start();
      setIsRecording(true);
      
      // Add user message to conversation
      setConversation(prev => [...prev, {
        role: 'user',
        content: '🎤 Recording... (speak now)',
        timestamp: new Date().toLocaleTimeString()
      }]);
      
    } catch (err) {
      console.error('Error starting recording:', err);
      setError('Failed to start recording. Please check microphone permissions.');
    }
  };

  const stopRecording = async () => {
    if (isRecording && mediaRecorderRef.current) {
      try {
        console.log('Stopping audio recording...');
        
        // Stop recording
        mediaRecorderRef.current.stop();
        setIsRecording(false);
        
        // Add user message to conversation
        setConversation(prev => [...prev, {
          role: 'user',
          content: '🎤 Processing audio...',
          timestamp: new Date().toLocaleTimeString()
        }]);
        
      } catch (err) {
        console.error('Error stopping recording:', err);
        setIsRecording(false);
      }
    }
  };



  const pauseInterview = async () => {
    try {
      await axios.post(`http://localhost:8765/sessions/${sessionId}/pause`);
      setIsPaused(true);
    } catch (err) {
      console.error('Error pausing interview:', err);
    }
  };

  const resumeInterview = async () => {
    try {
      await axios.post(`http://localhost:8765/sessions/${sessionId}/resume`);
      setIsPaused(false);
    } catch (err) {
      console.error('Error resuming interview:', err);
    }
  };

  const endInterview = async () => {
    try {
      await axios.post(`http://localhost:8765/sessions/${sessionId}/end`);
      onSessionEnd();
    } catch (err) {
      console.error('Error ending interview:', err);
    }
  };

  const handleTextSubmit = async () => {
    if (!textInput.trim()) return;
    
    const userText = textInput.trim();
    setTextInput('');
    
    // Add user message to conversation
    setConversation(prev => [...prev, {
      role: 'user',
      content: userText,
      timestamp: new Date().toLocaleTimeString()
    }]);
    
    // Send to backend via WebSocket
    if (websocketRef.current && websocketRef.current.readyState === WebSocket.OPEN) {
      websocketRef.current.send(JSON.stringify({
        type: 'text_response',
        text: userText
      }));
    }
  };

  const resetInterview = async () => {
    try {
      await axios.post(`http://localhost:8765/sessions/${sessionId}/end`);
      await startInterview();
      setConversation([]);
      setProgress({ current: 0, total: 6 });
      setInterviewStatus('idle');
      setIsPaused(false);
      setIsRecording(false);
    } catch (err) {
      console.error('Error resetting interview:', err);
    }
  };

  return (
    <div className="max-w-6xl mx-auto">
      {/* RTVI Audio Component */}
      {/* The RTVIClientAudio component is removed as per the edit hint */}
      
      {/* Interview Header */}
      <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6 mb-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">
              AI Interview Session
            </h2>
            <p className="text-gray-600">Session ID: {sessionId}</p>
          </div>
          
          <div className="flex items-center space-x-4">
            <div className="flex items-center space-x-2">
              <div className={`status-indicator ${
                interviewStatus === 'active' ? 'status-active' : 
                interviewStatus === 'paused' ? 'status-paused' : 
                interviewStatus === 'completed' ? 'status-completed' : ''
              }`}></div>
              <span className="text-sm font-medium text-gray-700 capitalize">
                {interviewStatus}
              </span>
            </div>
            
            <div className="text-sm text-gray-600">
              Question {progress.current} of {progress.total}
            </div>
          </div>
        </div>
        
        {/* Progress Bar */}
        <div className="w-full bg-gray-200 rounded-full h-2">
          <div 
            className="bg-blue-600 h-2 rounded-full transition-all duration-300"
            style={{ width: `${(progress.current / progress.total) * 100}%` }}
          ></div>
        </div>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Main Interview Area */}
        <div className="lg:col-span-2">
          {/* Current Question */}
          <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6 mb-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-3 flex items-center">
              <MessageSquare className="h-5 w-5 text-blue-600 mr-2" />
              Current Question
            </h3>
            <p className="text-gray-700 text-lg leading-relaxed">
              {currentQuestion || 'Preparing interview questions...'}
            </p>
          </div>

          {/* Voice Controls */}
          <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6 mb-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Voice Controls
            </h3>
            
            <div className="flex items-center justify-center space-x-6">
              {/* Recording Button */}
              <button
                onClick={isRecording ? stopRecording : startRecording}
                disabled={interviewStatus !== 'active' || isPaused}
                className={`w-20 h-20 rounded-full flex items-center justify-center transition-all duration-200 ${
                  isRecording 
                    ? 'bg-red-500 hover:bg-red-600 text-white' 
                    : 'bg-blue-500 hover:bg-blue-600 text-white'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                {isRecording ? (
                  <MicOff className="h-8 w-8" />
                ) : (
                  <Mic className="h-8 w-8" />
                )}
              </button>
              
              {/* Control Buttons */}
              <div className="flex space-x-3">
                {isPaused ? (
                  <button
                    onClick={resumeInterview}
                    className="btn-primary"
                  >
                    <Play className="h-4 w-4 mr-2" />
                    Resume
                  </button>
                ) : (
                  <button
                    onClick={pauseInterview}
                    disabled={interviewStatus !== 'active'}
                    className="btn-secondary"
                  >
                    <Pause className="h-4 w-4 mr-2" />
                    Pause
                  </button>
                )}
                
                <button
                  onClick={resetInterview}
                  className="btn-secondary"
                >
                  <RotateCcw className="h-4 w-4 mr-2" />
                  Reset
                </button>
                
                <button
                  onClick={endInterview}
                  className="btn-danger"
                >
                  <Square className="h-4 w-4 mr-2" />
                  End
                </button>
              </div>
            </div>
            
            {/* Recording Status */}
            {isRecording && (
              <div className="mt-4 text-center">
                <div className="audio-wave mx-auto">
                  {[...Array(8)].map((_, i) => (
                    <div key={i} className="audio-bar"></div>
                  ))}
                </div>
                <p className="text-red-600 font-medium mt-2">
                  Recording... Click to stop
                </p>
              </div>
            )}
            
            {/* Text Input for Testing */}
            <div className="mt-6 p-4 bg-gray-50 rounded-lg">
              <h4 className="text-sm font-medium text-gray-700 mb-2">Text Input (for testing)</h4>
              <div className="flex space-x-2">
                <input
                  type="text"
                  value={textInput}
                  onChange={(e) => setTextInput(e.target.value)}
                  placeholder="Type your response here..."
                  className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  onKeyPress={(e) => e.key === 'Enter' && handleTextSubmit()}
                />
                <button
                  onClick={handleTextSubmit}
                  disabled={!textInput.trim()}
                  className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Conversation Sidebar */}
        <div className="lg:col-span-1">
          <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6 h-96">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Conversation History
            </h3>
            
            <div className="space-y-3 max-h-80 overflow-y-auto">
              {conversation.length === 0 ? (
                <p className="text-gray-500 text-center py-8">
                  No conversation yet. Start speaking to begin!
                </p>
              ) : (
                conversation.map((message, index) => (
                  <div
                    key={index}
                    className={`p-3 rounded-lg ${
                      message.role === 'user' 
                        ? 'bg-blue-50 border border-blue-200' 
                        : 'bg-gray-50 border border-gray-200'
                    }`}
                  >
                    <div className="flex items-start space-x-2">
                      <div className={`w-2 h-2 rounded-full mt-2 ${
                        message.role === 'user' ? 'bg-blue-500' : 'bg-gray-500'
                      }`}></div>
                      <div className="flex-1">
                        <p className="text-sm font-medium text-gray-700 capitalize">
                          {message.role}
                        </p>
                        <p className="text-sm text-gray-600 mt-1">
                          {message.content}
                        </p>
                        <p className="text-xs text-gray-400 mt-1">
                          {message.timestamp}
                        </p>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-red-600">{error}</p>
          <button
            onClick={() => setError(null)}
            className="text-red-500 hover:text-red-700 text-sm mt-2"
          >
            Dismiss
          </button>
        </div>
      )}
    </div>
  );
};

export default InterviewInterface;
