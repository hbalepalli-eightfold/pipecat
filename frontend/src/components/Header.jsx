import React from 'react';
import { Mic, Users, Settings } from 'lucide-react';

const Header = () => {
  return (
    <header className="bg-white shadow-lg border-b border-gray-200">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <div className="bg-blue-600 p-2 rounded-lg">
              <Mic className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                Pipecat AI Interview Agent
              </h1>
              <p className="text-sm text-gray-600">
                Real-time voice AI interviews powered by Pipecat
              </p>
            </div>
          </div>
          
          <nav className="flex items-center space-x-6">
            <a 
              href="#features" 
              className="text-gray-600 hover:text-blue-600 transition-colors duration-200 flex items-center space-x-2"
            >
              <Users className="h-5 w-5" />
              <span>Features</span>
            </a>
            <a 
              href="#settings" 
              className="text-gray-600 hover:text-blue-600 transition-colors duration-200 flex items-center space-x-2"
            >
              <Settings className="h-5 w-5" />
              <span>Settings</span>
            </a>
          </nav>
        </div>
      </div>
    </header>
  );
};

export default Header;
