import React, { useEffect, useState, useMemo } from 'react';
import { Box, Text, Spinner, ChakraProvider } from '@chakra-ui/react';
import LoginLayout from './LoginLayout';
import AuthWrapper from './AuthWrapper';
import App from '../App';

interface CognitoConfig {
  region: string;
  userPoolId: string;
  userPoolWebClientId: string;
  authenticationFlowType: string;
}

export default function AppConfigured() {
  const [cognitoConfig, setCognitoConfig] = useState<CognitoConfig | null>(null);
  const [configLoaded, setConfigLoaded] = useState(false);

  // Load Cognito configuration from global variable set by main.tsx
  useEffect(() => {
    const loadCognitoConfig = () => {
      if (typeof window !== 'undefined' && (window as any).__AWS_EXPORTS__) {
        const awsExports = (window as any).__AWS_EXPORTS__;
        if (awsExports?.Auth?.Cognito) {
          const config: CognitoConfig = {
            region: awsExports.region || 'us-east-1',
            userPoolId: awsExports.Auth.Cognito.userPoolId,
            userPoolWebClientId: awsExports.Auth.Cognito.userPoolClientId,
            authenticationFlowType: 'USER_PASSWORD_AUTH'
          };
          setCognitoConfig(config);
          console.log('🔐 Loaded Cognito configuration:', config);
          setConfigLoaded(true);
          return true; // Successfully loaded
        }
      }
      return false; // Not loaded
    };

    // Try to load immediately
    const loaded = loadCognitoConfig();

    // If not loaded, try again after a short delay (in case main.tsx is still loading)
    if (!loaded) {
      const timeout = setTimeout(() => {
        const retryLoaded = loadCognitoConfig();
        if (!retryLoaded) {
          // If still not loaded after retry, mark as loaded anyway to prevent infinite loading
          setConfigLoaded(true);
        }
      }, 100);
      return () => clearTimeout(timeout);
    }
  }, []); // Empty dependency array - only run once on mount

  // Check if we're using real Cognito (not mock) - handle null case
  const isRealCognito = useMemo(() => {
    return cognitoConfig?.userPoolWebClientId && cognitoConfig.userPoolWebClientId !== 'mock-client-id';
  }, [cognitoConfig?.userPoolWebClientId]);

  // Show loading state while configuration is being loaded
  if (!configLoaded) {
    return (
      <ChakraProvider>
        <Box
          width="100vw"
          height="100vh"
          display="flex"
          justifyContent="center"
          alignItems="center"
          backgroundColor="gray.50"
        >
          <Box textAlign="center">
            <Spinner size="xl" color="blue.500" thickness="4px" mb={4} />
            <Text color="gray.600" fontSize="sm">
              Loading configuration...
            </Text>
          </Box>
        </Box>
      </ChakraProvider>
    );
  }

  return (
    <ChakraProvider>
      {isRealCognito ? (
        // Production mode - Amplify authentication REQUIRED
        <LoginLayout>
          <AuthWrapper />
        </LoginLayout>
      ) : (
        // Development mode - no authentication
        <>
          <Box
            padding="12px 16px"
            backgroundColor="yellow.100"
            color="yellow.800"
            borderRadius="4px"
            margin="10px"
            border="1px solid"
            borderColor="yellow.300"
            fontSize="14px"
          >
            <Text fontWeight="bold">Development Mode:</Text>
            <Text>Running with mock Amplify configuration. Authentication is disabled.</Text>
          </Box>
          <App />
        </>
      )}
    </ChakraProvider>
  );
}
