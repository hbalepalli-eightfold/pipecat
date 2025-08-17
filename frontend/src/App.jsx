import React, { useState } from 'react';
import InterviewInterface from './components/InterviewInterface';
import SessionManager from './components/SessionManager';
import Header from './components/Header';
import { RTVIClient } from "@pipecat-ai/client-js";
import { RTVIClientProvider } from "@pipecat-ai/client-react";
import { DailyTransport } from "@pipecat-ai/daily-transport";
import './App.css';

function App() {
  const [currentSession, setCurrentSession] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  // Create the RTVI client instance
  const client = new RTVIClient({
    transport: new DailyTransport(),
    params: {
      baseUrl: process.env.REACT_APP_BACKEND_URL || 'http://localhost:8765'
    },
    enableMic: true,
  });

  return (
    <RTVIClientProvider client={client}>
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
        <Header />
        
        <main className="container mx-auto px-4 py-8">
          {!currentSession ? (
            <SessionManager 
              onSessionCreated={setCurrentSession}
              onConnectionStatus={setIsConnected}
            />
          ) : (
            <InterviewInterface 
              sessionId={currentSession}
              onSessionEnd={() => setCurrentSession(null)}
              isConnected={isConnected}
            />
          )}
        </main>
      </div>
    </RTVIClientProvider>
  );
}

export default App;
