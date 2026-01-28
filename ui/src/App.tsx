import React, { useState } from 'react';
import { Flex, Box, Button, HStack, Text } from '@chakra-ui/react';
import Dashboard from './pages/Dashboard';
import FileConverter from './pages/file_converter';

interface MenuItem {
  id: string;
  label: string;
}

interface SimpleSidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

interface AuthUser {
  username: string;
  userId: string;
  email?: string;
  name?: string;
}

interface AppProps {
  user?: AuthUser;
  signOut?: () => void;
}

// Simple sidebar component
const SimpleSidebar: React.FC<SimpleSidebarProps> = ({ activeTab, setActiveTab }) => {
  const menuItems: MenuItem[] = [
    { id: 'dashboard', label: 'Dashboard' },
    { id: 'file-converter', label: 'File Converter' }
  ];

  return (
    <Box
      bg="blue.700"
      color="white"
      w="200px"
      h="100vh"
      p={4}
    >
      <Box fontSize="xl" fontWeight="bold" mb={6}>AWS Tools</Box>
      {menuItems.map(item => (
        <Box
          key={item.id}
          p={2}
          mb={2}
          cursor="pointer"
          bg={activeTab === item.id ? 'blue.500' : 'transparent'}
          borderRadius="md"
          onClick={() => setActiveTab(item.id)}
          _hover={{ bg: 'blue.600' }}
        >
          {item.label}
        </Box>
      ))}
    </Box>
  );
};

const App: React.FC<AppProps> = ({ user, signOut }) => {
  const [activeTab, setActiveTab] = useState<string>('dashboard');

  const renderContent = (): React.ReactElement => {
    switch (activeTab) {
      case 'dashboard':
        return <Dashboard />;
      case 'file-converter':
        return <FileConverter />;
      default:
        return <Dashboard />;
    }
  };

  return (
    <Flex h="100vh" direction="column">
      {/* Top Navigation Bar */}
      {user && signOut && (
        <Box bg="white" borderBottom="1px" borderColor="gray.200" px={4} py={2}>
          <HStack justify="space-between">
            <Text fontSize="lg" fontWeight="bold" color="blue.600">
              Code Converter
            </Text>
            <HStack>
              <Text fontSize="sm" color="gray.600">
                Welcome, {user.name || user.username}
              </Text>
              <Button size="sm" variant="outline" onClick={signOut}>
                Sign Out
              </Button>
            </HStack>
          </HStack>
        </Box>
      )}

      {/* Main Content */}
      <Flex flex="1">
        <SimpleSidebar activeTab={activeTab} setActiveTab={setActiveTab} />
        <Box flex="1" p={5} overflow="auto">
          {renderContent()}
        </Box>
      </Flex>
    </Flex>
  );
};

export default App;
