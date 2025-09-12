import React from 'react';
import ReactDOM from 'react-dom/client';
import { Amplify } from 'aws-amplify';
import AppConfigured from './components/AppConfigured';
import { ConfigManager } from './config';
import './styles/auth.css';

// Initialize configuration and Amplify
const initializeApp = async () => {
  try {
    // Load configuration first (this will set global aws-exports)
    const configManager = ConfigManager.getInstance();
    await configManager.loadConfig();

    // Check if we have aws-exports data
    const awsExports = configManager.awsExports;
    if (awsExports?.Auth?.Cognito) {
      // Create Amplify configuration from aws-exports
      const amplifyConfig = {
        Auth: {
          Cognito: {
            region: awsExports.region || 'us-east-1',
            userPoolId: awsExports.Auth.Cognito.userPoolId,
            userPoolClientId: awsExports.Auth.Cognito.userPoolClientId,
            loginWith: {
              email: true,
              username: false,
              phone: false
            }
          }
        }
      };

      Amplify.configure(amplifyConfig);
      console.log('✅ Amplify configured with aws-exports.json');
    } else {
      console.log('⚠️ No Cognito configuration found in aws-exports.json');
    }
  } catch (error) {
    console.error('❌ Failed to initialize app configuration:', error);
  }
};

// Development mode logging
console.log('🔄 Application starting...');
const timestamp = Date.now();
console.log(`🕐 App loaded at: ${new Date(timestamp).toLocaleTimeString()}`);

const root = ReactDOM.createRoot(
  document.getElementById('root') as HTMLElement
);

// Initialize app with async configuration loading
initializeApp().then(() => {
  root.render(
    <React.StrictMode>
      <AppConfigured />
    </React.StrictMode>
  );
}).catch(error => {
  console.error('Failed to initialize app:', error);
  // Render anyway with fallback configuration
  root.render(
    <React.StrictMode>
      <AppConfigured />
    </React.StrictMode>
  );
});
