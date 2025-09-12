import React, { useState, useEffect } from 'react';
import { signIn, getCurrentUser, confirmSignIn, resetPassword, confirmResetPassword } from 'aws-amplify/auth';
import {
  Box,
  Button,
  Input,
  FormControl,
  FormLabel,
  VStack,
  HStack,
  Heading,
  Alert,
  AlertIcon,
  Container,
  Text,
  Spinner,
  Link,
  Divider,
  List,
  ListItem,
  ListIcon,
  useColorModeValue
} from '@chakra-ui/react';
import { CheckCircleIcon, ArrowBackIcon } from '@chakra-ui/icons';
import TopNavBar from './TopNavBar';

interface LoginLayoutProps {
  children: React.ReactNode;
}

type AuthState = 'SIGN_IN' | 'NEW_PASSWORD_REQUIRED' | 'FORGOT_PASSWORD' | 'CONFIRM_RESET_CODE';

export default function LoginLayout({ children }: LoginLayoutProps) {
  const [user, setUser] = useState<any>(null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [resetCode, setResetCode] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  const [authState, setAuthState] = useState<AuthState>('SIGN_IN');
  const [signInResult, setSignInResult] = useState<any>(null);

  // Color mode values - using proper Chakra UI gradient syntax
  const bgProps = useColorModeValue(
    {
      bgGradient: 'linear(to-b, gray.50, white, blue.50)'
    },
    {
      bgGradient: 'linear(to-b, gray.900, gray.800, blue.900)'
    }
  );
  const cardBg = useColorModeValue('white', 'gray.800');
  const borderColor = useColorModeValue('gray.200', 'gray.600');
  const textColor = useColorModeValue('gray.600', 'gray.300');

  useEffect(() => {
    checkAuthState();
  }, []);

  const checkAuthState = async () => {
    try {
      const currentUser = await getCurrentUser();
      setUser(currentUser);
    } catch (err) {
      setUser(null);
    } finally {
      setIsCheckingAuth(false);
    }
  };

  const validatePassword = (password: string): string[] => {
    const errors: string[] = [];
    if (password.length < 8) {
      errors.push('Password must be at least 8 characters long');
    }
    if (!/[A-Z]/.test(password)) {
      errors.push('Password must contain at least one uppercase letter');
    }
    if (!/[a-z]/.test(password)) {
      errors.push('Password must contain at least one lowercase letter');
    }
    if (!/[0-9]/.test(password)) {
      errors.push('Password must contain at least one number');
    }
    if (!/[^A-Za-z0-9]/.test(password)) {
      errors.push('Password must contain at least one special character');
    }
    return errors;
  };

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');
    setSuccess('');

    try {
      const result = await signIn({
        username: email,
        password: password,
      });

      if (result.isSignedIn) {
        await checkAuthState();
      } else if (result.nextStep?.signInStep === 'CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED') {
        setAuthState('NEW_PASSWORD_REQUIRED');
        setSignInResult(result);
      }
    } catch (err: any) {
      console.error('Sign in error:', err);
      switch (err.code) {
        case 'UserNotConfirmedException':
          setError('Account not confirmed. Please check your email for confirmation instructions.');
          break;
        case 'NotAuthorizedException':
          setError('Invalid email or password. Please try again.');
          break;
        case 'UserNotFoundException':
          setError('User not found. Please check your email address.');
          break;
        case 'TooManyRequestsException':
          setError('Too many failed attempts. Please try again later.');
          break;
        default:
          setError(err.message || 'An error occurred during sign in.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    const passwordErrors = validatePassword(newPassword);
    if (passwordErrors.length > 0) {
      setError(passwordErrors.join('. '));
      return;
    }

    setIsLoading(true);

    try {
      const result = await confirmSignIn({
        challengeResponse: newPassword,
      });

      if (result.isSignedIn) {
        await checkAuthState();
      }
    } catch (err: any) {
      console.error('New password error:', err);
      switch (err.code) {
        case 'InvalidPasswordException':
          setError('Password does not meet security requirements. Please try a stronger password.');
          break;
        case 'NotAuthorizedException':
          setError('Session expired. Please sign in again.');
          setAuthState('SIGN_IN');
          setSignInResult(null);
          break;
        default:
          setError(err.message || 'Failed to set new password');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');
    setSuccess('');

    try {
      await resetPassword({ username: email });
      setSuccess('Password reset code sent to your email. Please check your inbox.');
      setAuthState('CONFIRM_RESET_CODE');
    } catch (err: any) {
      console.error('Forgot password error:', err);
      switch (err.code) {
        case 'UserNotFoundException':
          setError('User not found. Please check your email address.');
          break;
        case 'LimitExceededException':
          setError('Too many requests. Please try again later.');
          break;
        default:
          setError(err.message || 'Failed to send reset code');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleConfirmResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (newPassword !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }

    const passwordErrors = validatePassword(newPassword);
    if (passwordErrors.length > 0) {
      setError(passwordErrors.join('. '));
      return;
    }

    setIsLoading(true);

    try {
      await confirmResetPassword({
        username: email,
        confirmationCode: resetCode,
        newPassword: newPassword,
      });
      setSuccess('Password reset successfully! You can now sign in with your new password.');
      setAuthState('SIGN_IN');
      setResetCode('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err: any) {
      console.error('Confirm reset password error:', err);
      switch (err.code) {
        case 'CodeMismatchException':
          setError('Invalid reset code. Please check your email and try again.');
          break;
        case 'ExpiredCodeException':
          setError('Reset code has expired. Please request a new one.');
          break;
        case 'InvalidPasswordException':
          setError('Password does not meet security requirements.');
          break;
        default:
          setError(err.message || 'Failed to reset password');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleBackToSignIn = () => {
    setAuthState('SIGN_IN');
    setSignInResult(null);
    setNewPassword('');
    setConfirmPassword('');
    setResetCode('');
    setError('');
    setSuccess('');
  };

  // Loading state while checking authentication
  if (isCheckingAuth) {
    return (
      <Box width="100vw" height="100vh" display="flex" flexDirection="column">
        <TopNavBar />
        <Box
          flex="1"
          display="flex"
          alignItems="center"
          justifyContent="center"
          {...bgProps}
        >
          <VStack spacing={4}>
            <Spinner size="xl" color="blue.500" thickness="4px" />
            <Text color={textColor} fontSize="lg">
              Checking authentication...
            </Text>
          </VStack>
        </Box>
      </Box>
    );
  }

  // If user is authenticated, render the children
  if (user) {
    return <>{children}</>;
  }

  // Render authentication forms
  return (
    <Box width="100vw" height="100vh" display="flex" flexDirection="column">
      <TopNavBar />
      <Box
        flex="1"
        display="flex"
        alignItems="center"
        justifyContent="center"
        {...bgProps}
        p={4}
      >
      <Container maxW="md">
        <Box
          bg={cardBg}
          borderRadius="xl"
          boxShadow="2xl"
          border="1px"
          borderColor={borderColor}
          p={8}
          transform="translateY(0)"
          transition="all 0.3s ease"
          _hover={{ transform: 'translateY(-2px)', boxShadow: '3xl' }}
        >
          {/* Header */}
          <VStack spacing={6} mb={8}>
            <Heading size="xl" color="blue.600" textAlign="center">
              Code Converter
            </Heading>
            <Text color={textColor} textAlign="center" fontSize="md">
              {authState === 'SIGN_IN' && 'Please sign in with your authorized account to continue'}
              {authState === 'NEW_PASSWORD_REQUIRED' && 'Your temporary password has expired. Please set a new password to continue.'}
              {authState === 'FORGOT_PASSWORD' && 'Enter your email address to receive a password reset code'}
              {authState === 'CONFIRM_RESET_CODE' && 'Enter the reset code sent to your email and your new password'}
            </Text>
          </VStack>

          {/* Error/Success Messages */}
          {error && (
            <Alert status="error" mb={6} borderRadius="lg">
              <AlertIcon />
              <Text fontSize="sm">{error}</Text>
            </Alert>
          )}

          {success && (
            <Alert status="success" mb={6} borderRadius="lg">
              <AlertIcon />
              <Text fontSize="sm">{success}</Text>
            </Alert>
          )}

          {/* Sign In Form */}
          {authState === 'SIGN_IN' && (
            <form onSubmit={handleSignIn}>
              <VStack spacing={6}>
                <FormControl isRequired>
                  <FormLabel color={textColor}>Email Address</FormLabel>
                  <Input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Enter your email address"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                    _hover={{ borderColor: 'blue.300' }}
                  />
                </FormControl>

                <FormControl isRequired>
                  <FormLabel color={textColor}>Password</FormLabel>
                  <Input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                    _hover={{ borderColor: 'blue.300' }}
                  />
                </FormControl>

                <Button
                  type="submit"
                  colorScheme="blue"
                  size="lg"
                  width="100%"
                  isLoading={isLoading}
                  loadingText="Signing in..."
                  borderRadius="lg"
                  _hover={{ transform: 'translateY(-1px)' }}
                  transition="all 0.2s"
                >
                  Sign In
                </Button>

                <Divider />

                <Link
                  color="blue.500"
                  fontSize="sm"
                  onClick={() => setAuthState('FORGOT_PASSWORD')}
                  _hover={{ color: 'blue.600', textDecoration: 'underline' }}
                  cursor="pointer"
                >
                  Forgot your password?
                </Link>
              </VStack>
            </form>
          )}

          {/* New Password Required Form */}
          {authState === 'NEW_PASSWORD_REQUIRED' && (
            <form onSubmit={handleNewPassword}>
              <VStack spacing={6}>
                <FormControl isRequired>
                  <FormLabel color={textColor}>New Password</FormLabel>
                  <Input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Enter your new password"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                  />
                </FormControl>

                <FormControl isRequired>
                  <FormLabel color={textColor}>Confirm New Password</FormLabel>
                  <Input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Confirm your new password"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                  />
                </FormControl>

                {/* Password Requirements */}
                <Box bg="blue.50" borderRadius="lg" p={4} w="100%">
                  <Text color="blue.800" fontSize="sm" fontWeight="medium" mb={2}>
                    Password Requirements:
                  </Text>
                  <List spacing={1} fontSize="sm" color="blue.700">
                    <ListItem>
                      <ListIcon as={CheckCircleIcon} color="blue.500" />
                      At least 8 characters long
                    </ListItem>
                    <ListItem>
                      <ListIcon as={CheckCircleIcon} color="blue.500" />
                      At least one uppercase letter
                    </ListItem>
                    <ListItem>
                      <ListIcon as={CheckCircleIcon} color="blue.500" />
                      At least one lowercase letter
                    </ListItem>
                    <ListItem>
                      <ListIcon as={CheckCircleIcon} color="blue.500" />
                      At least one number
                    </ListItem>
                    <ListItem>
                      <ListIcon as={CheckCircleIcon} color="blue.500" />
                      At least one special character
                    </ListItem>
                  </List>
                </Box>

                <VStack spacing={3} w="100%">
                  <Button
                    type="submit"
                    colorScheme="blue"
                    size="lg"
                    width="100%"
                    isLoading={isLoading}
                    loadingText="Setting password..."
                    borderRadius="lg"
                  >
                    Set New Password
                  </Button>

                  <Button
                    variant="ghost"
                    leftIcon={<ArrowBackIcon />}
                    onClick={handleBackToSignIn}
                    size="sm"
                  >
                    Back to Sign In
                  </Button>
                </VStack>
              </VStack>
            </form>
          )}

          {/* Forgot Password Form */}
          {authState === 'FORGOT_PASSWORD' && (
            <form onSubmit={handleForgotPassword}>
              <VStack spacing={6}>
                <FormControl isRequired>
                  <FormLabel color={textColor}>Email Address</FormLabel>
                  <Input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Enter your email address"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                  />
                </FormControl>

                <VStack spacing={3} w="100%">
                  <Button
                    type="submit"
                    colorScheme="blue"
                    size="lg"
                    width="100%"
                    isLoading={isLoading}
                    loadingText="Sending reset code..."
                    borderRadius="lg"
                  >
                    Send Reset Code
                  </Button>

                  <Button
                    variant="ghost"
                    leftIcon={<ArrowBackIcon />}
                    onClick={handleBackToSignIn}
                    size="sm"
                  >
                    Back to Sign In
                  </Button>
                </VStack>
              </VStack>
            </form>
          )}

          {/* Confirm Reset Code Form */}
          {authState === 'CONFIRM_RESET_CODE' && (
            <form onSubmit={handleConfirmResetPassword}>
              <VStack spacing={6}>
                <FormControl isRequired>
                  <FormLabel color={textColor}>Reset Code</FormLabel>
                  <Input
                    type="text"
                    value={resetCode}
                    onChange={(e) => setResetCode(e.target.value)}
                    placeholder="Enter the 6-digit code from your email"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                    textAlign="center"
                    letterSpacing="wider"
                  />
                </FormControl>

                <FormControl isRequired>
                  <FormLabel color={textColor}>New Password</FormLabel>
                  <Input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="Enter your new password"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                  />
                </FormControl>

                <FormControl isRequired>
                  <FormLabel color={textColor}>Confirm New Password</FormLabel>
                  <Input
                    type="password"
                    value={confirmPassword}
                    onChange={(e) => setConfirmPassword(e.target.value)}
                    placeholder="Confirm your new password"
                    size="lg"
                    borderRadius="lg"
                    focusBorderColor="blue.500"
                  />
                </FormControl>

                <VStack spacing={3} w="100%">
                  <Button
                    type="submit"
                    colorScheme="blue"
                    size="lg"
                    width="100%"
                    isLoading={isLoading}
                    loadingText="Resetting password..."
                    borderRadius="lg"
                  >
                    Reset Password
                  </Button>

                  <HStack spacing={4}>
                    <Button
                      variant="ghost"
                      leftIcon={<ArrowBackIcon />}
                      onClick={() => setAuthState('FORGOT_PASSWORD')}
                      size="sm"
                    >
                      Back
                    </Button>
                    <Button
                      variant="ghost"
                      onClick={handleBackToSignIn}
                      size="sm"
                    >
                      Sign In
                    </Button>
                  </HStack>
                </VStack>
              </VStack>
            </form>
          )}
        </Box>
      </Container>
      </Box>
    </Box>
  );
}
