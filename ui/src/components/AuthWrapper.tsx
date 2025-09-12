import React, { useState, useEffect } from 'react';
import { getCurrentUser, signOut } from 'aws-amplify/auth';
import { Box, Spinner, Text } from '@chakra-ui/react';
import App from '../App';

interface AuthUser {
  username: string;
  userId: string;
  email?: string;
  name?: string;
  signInDetails?: {
    loginId?: string;
    authFlowType?: string;
  };
}

export default function AuthWrapper() {
  const [user, setUser] = useState<AuthUser | undefined>(undefined);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    checkAuthState();
  }, []);

  const checkAuthState = async () => {
    try {
      const currentUser = await getCurrentUser();

      // Extract the actual email from signInDetails.loginId
      const actualEmail = currentUser.signInDetails?.loginId || '';
      const displayName = actualEmail ? actualEmail.split('@')[0] : 'User';

      // Convert Amplify user to our AuthUser format
      const authUser: AuthUser = {
        username: displayName, // Use email prefix as username
        userId: currentUser.userId || currentUser.username,
        email: actualEmail, // Use the actual email from signInDetails
        name: displayName, // Use email prefix as display name
        signInDetails: {
          loginId: actualEmail, // Keep the actual email
          authFlowType: 'USER_PASSWORD_AUTH'
        }
      };

      setUser(authUser);
    } catch (err) {
      console.error('Auth check failed:', err);
      setUser(undefined);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSignOut = async () => {
    try {
      await signOut();
      setUser(undefined);
      // Optionally reload the page to reset app state
      window.location.reload();
    } catch (err) {
      console.error('Sign out error:', err);
    }
  };

  if (isLoading) {
    return (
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
            Loading your workspace...
          </Text>
        </Box>
      </Box>
    );
  }

  return <App user={user} signOut={handleSignOut} />;
}
