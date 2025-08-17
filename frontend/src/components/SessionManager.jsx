import React, { useState, useEffect } from 'react';
import { Play, Mic, Clock, Users, CheckCircle } from 'lucide-react';
import axios from 'axios';

// Configure axios defaults
axios.defaults.baseURL = '';
axios.defaults.timeout = 10000; // 10 second timeout

const SessionManager = ({ onSessionCreated, onConnectionStatus }) => {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sessions, setSessions] = useState([]);

  useEffect(() => {
    fetchSessions();
  }, []);

  const fetchSessions = async () => {
    try {
      const response = await axios.get('http://localhost:8765/sessions');
      setSessions(response.data);
    } catch (err) {
      console.error('Error fetching sessions:', err);
    }
  };

  const createNewSession = async () => {
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await axios.post('http://localhost:8765/sessions');
      const { session_id } = response.data;
      
      // Session created successfully, notify parent component
      onConnectionStatus(true);
      onSessionCreated(session_id);
      
    } catch (err) {
      console.error('Error creating session:', err);
      setError('Failed to create interview session. Please try again.');
      setIsLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto">
      {/* Hero Section */}
      <div className="text-center mb-12">
        <div className="bg-blue-600 w-20 h-20 rounded-full flex items-center justify-center mx-auto mb-6">
          <Mic className="h-10 w-10 text-white" />
        </div>
        <h2 className="text-4xl font-bold text-gray-900 mb-4">
          Start Your AI Interview
        </h2>
        <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
          Experience the future of interviewing with our AI-powered voice agent. 
          Get real-time responses, natural conversations, and professional insights.
        </p>
        
        <button
          onClick={createNewSession}
          disabled={isLoading}
          className="btn-primary text-lg px-8 py-4 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isLoading ? (
            <div className="flex items-center space-x-2">
              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
              <span>Creating Session...</span>
            </div>
          ) : (
            <div className="flex items-center space-x-2">
              <Play className="h-5 w-5" />
              <span>Start New Interview</span>
            </div>
          )}
        </button>
        
        {error && (
          <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-red-600">{error}</p>
          </div>
        )}
      </div>

      {/* Features Grid */}
      <div className="grid md:grid-cols-3 gap-8 mb-12">
        <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-200">
          <div className="bg-blue-100 w-12 h-12 rounded-lg flex items-center justify-center mb-4">
            <Mic className="h-6 w-6 text-blue-600" />
          </div>
          <h3 className="text-xl font-semibold text-gray-900 mb-2">
            Real-time Voice
          </h3>
          <p className="text-gray-600">
            Ultra-low latency voice conversations with natural speech recognition and synthesis.
          </p>
        </div>
        
        <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-200">
          <div className="bg-green-100 w-12 h-12 rounded-lg flex items-center justify-center mb-4">
            <Users className="h-6 w-6 text-green-600" />
          </div>
          <h3 className="text-xl font-semibold text-gray-900 mb-2">
            AI Interviewer
          </h3>
          <p className="text-gray-600">
            Intelligent AI that adapts to your responses and asks relevant follow-up questions.
          </p>
        </div>
        
        <div className="bg-white p-6 rounded-xl shadow-lg border border-gray-200">
          <div className="bg-purple-100 w-12 h-12 rounded-lg flex items-center justify-center mb-4">
            <Clock className="h-6 w-6 text-purple-600" />
          </div>
          <h3 className="text-xl font-semibold text-gray-900 mb-2">
            Structured Flow
          </h3>
          <p className="text-gray-600">
            Organized interview process with predefined questions and natural progression.
          </p>
        </div>
      </div>

      {/* Session Stats */}
      <div className="bg-white rounded-xl shadow-lg border border-gray-200 p-6">
        <h3 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
          <CheckCircle className="h-5 w-5 text-green-600 mr-2" />
          Interview Statistics
        </h3>
        
        <div className="grid md:grid-cols-4 gap-6">
          <div className="text-center">
            <div className="text-3xl font-bold text-blue-600">
              {sessions.total_sessions || 0}
            </div>
            <div className="text-sm text-gray-600">Total Sessions</div>
          </div>
          
          <div className="text-center">
            <div className="text-3xl font-bold text-green-600">
              {sessions.active_sessions || 0}
            </div>
            <div className="text-sm text-gray-600">Active Sessions</div>
          </div>
          
          <div className="text-center">
            <div className="text-3xl font-bold text-yellow-600">
              {sessions.paused_sessions || 0}
            </div>
            <div className="text-sm text-gray-600">Paused Sessions</div>
          </div>
          
          <div className="text-center">
            <div className="text-3xl font-bold text-gray-600">
              {sessions.completed_sessions || 0}
            </div>
            <div className="text-sm text-gray-600">Completed Sessions</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SessionManager;
