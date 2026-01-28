import React from 'react';
import {
  Box,
  VStack,
  Text,
  Icon,
  Flex,
  Divider,
  Link
} from '@chakra-ui/react';
import {
  InfoIcon,
  ArrowRightIcon,
  ViewIcon,
  EditIcon,
  SettingsIcon,
  QuestionIcon,
  StarIcon
} from '@chakra-ui/icons';

interface NavItemProps {
  icon: React.ElementType;
  children: React.ReactNode;
  onClick: () => void;
  isActive: boolean;
}

const NavItem: React.FC<NavItemProps> = ({ icon, children, onClick, isActive }) => {
  return (
    <Flex
      align="center"
      p="3"
      mx="2"
      borderRadius="md"
      role="group"
      cursor="pointer"
      bg={isActive ? 'blue.50' : 'transparent'}
      color={isActive ? 'blue.600' : 'gray.700'}
      fontWeight={isActive ? 'medium' : 'normal'}
      onClick={onClick}
      _hover={{
        bg: isActive ? 'blue.50' : 'gray.100',
      }}
    >
      <Icon
        mr="4"
        fontSize="18"
        color={isActive ? 'blue.500' : 'gray.500'}
        as={icon}
      />
      <Text fontSize="sm">{children}</Text>
      {isActive && (
        <Box
          position="absolute"
          right="0"
          w="4px"
          h="24px"
          bg="blue.500"
          borderLeftRadius="md"
        />
      )}
    </Flex>
  );
};

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab }) => {
  return (
    <Box
      bg="white"
      borderRight="1px"
      borderRightColor="gray.200"
      w="250px"
      pos="fixed"
      h="full"
    >
      <Flex h="16" alignItems="center" mx="4" justifyContent="space-between">
        <Flex alignItems="center">
          <Box
            bg="blue.500"
            borderRadius="md"
            p="2"
            mr="2"
            display="flex"
            alignItems="center"
            justifyContent="center"
            color="white"
          >
            <Icon as={StarIcon} boxSize={5} />
          </Box>
          <Text fontSize="lg" fontWeight="bold">
            AWS Infrastructure
          </Text>
        </Flex>
      </Flex>
      <Box
        bg="green.50"
        px="4"
        py="2"
        mx="4"
        mb="6"
        borderRadius="md"
        borderLeftWidth="4px"
        borderLeftColor="green.500"
      >
        <Text fontSize="xs" color="green.600" fontWeight="medium">v2.1 Ready</Text>
      </Box>
      <VStack spacing={0} align="stretch">
        <NavItem
          icon={InfoIcon}
          isActive={activeTab === 'dashboard'}
          onClick={() => setActiveTab('dashboard')}
        >
          Dashboard
        </NavItem>
        <NavItem
          icon={ArrowRightIcon}
          isActive={activeTab === 'migration-assistant'}
          onClick={() => setActiveTab('migration-assistant')}
        >
          Migration Assistant
        </NavItem>
        <NavItem
          icon={ViewIcon}
          isActive={activeTab === 'file-converter'}
          onClick={() => setActiveTab('file-converter')}
        >
          File Converter
        </NavItem>
        <NavItem
          icon={EditIcon}
          isActive={activeTab === 'remediation-library'}
          onClick={() => setActiveTab('remediation-library')}
        >
          Remediation Library
        </NavItem>

        <Divider my="4" />

        <Text px="6" py="2" fontSize="xs" fontWeight="medium" color="gray.500">
          ADMINISTRATION
        </Text>
        <NavItem
          icon={SettingsIcon}
          isActive={activeTab === 'settings'}
          onClick={() => setActiveTab('settings')}
        >
          Settings
        </NavItem>
        <NavItem
          icon={QuestionIcon}
          isActive={activeTab === 'help'}
          onClick={() => setActiveTab('help')}
        >
          Help & Support
        </NavItem>
      </VStack>

      <Box position="absolute" bottom="5" w="full" px="4">
        <Flex
          bg="gray.50"
          borderRadius="md"
          p="3"
          alignItems="center"
          borderWidth="1px"
          borderColor="gray.200"
        >
          <Box
            rounded="full"
            bg="gray.200"
            p="1"
            mr="3"
            display="flex"
            alignItems="center"
            justifyContent="center"
          >
            <Text fontSize="sm" fontWeight="bold" color="gray.700">
              AI
            </Text>
          </Box>
          <Box>
            <Text fontSize="xs">AI-Powered</Text>
            <Text fontSize="xs" fontWeight="medium">Infrastructure Optimization</Text>
          </Box>
        </Flex>
      </Box>
    </Box>
  );
};

export default Sidebar;
