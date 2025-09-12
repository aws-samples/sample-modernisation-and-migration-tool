import React, { useState } from 'react';
import {
  Box,
  Text,
  Checkbox,
  // Stack,
  Button,
  Badge,
  Heading,
  Flex,
  Table,
  Thead,
  Tbody,
  Tr,
  Th,
  Td,
  Icon,
  Input,
  InputGroup,
  InputLeftElement
} from '@chakra-ui/react';
import { FiSearch, FiCheckCircle, FiClock, FiAlertCircle } from 'react-icons/fi';

const mockAccounts = [
  { id: 'DevOps-123456789', ou: 'Legacy OU', status: 'Not Analyzed', selected: false },
  { id: 'WebApp-987654321', ou: 'Legacy OU', status: 'Not Analyzed', selected: false },
  { id: 'DataAnalytics-112233445', ou: 'Legacy OU', status: 'Analyzed', selected: false },
  { id: 'Marketing-998877665', ou: 'DMZ OU', status: 'Not Analyzed', selected: false },
  { id: 'CRM-223344556', ou: 'DMZ OU', status: 'In Progress', selected: false },
  { id: 'Finance-335566778', ou: 'Legacy OU', status: 'Not Analyzed', selected: false },
  { id: 'HR-446677889', ou: 'DMZ OU', status: 'Analyzed', selected: false },
  { id: 'Legal-557788990', ou: 'DMZ OU', status: 'Not Analyzed', selected: false },
  { id: 'IT-668899001', ou: 'Legacy OU', status: 'In Progress', selected: false },
  { id: 'Sales-779900112', ou: 'DMZ OU', status: 'Not Analyzed', selected: false },
];

interface Account {
  id: string;
  ou: string;
  status: string;
  selected: boolean;
}

interface AccountSelectorProps {
  onSelectionChange?: (selectedAccounts: Account[]) => void;
}

const AccountSelector: React.FC<AccountSelectorProps> = ({ onSelectionChange }) => {
  const [accounts, setAccounts] = useState<Account[]>(mockAccounts);
  const [showAll, setShowAll] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>('');

  const handleToggleAccount = (index: number): void => {
    const newAccounts = [...accounts];
    newAccounts[index].selected = !newAccounts[index].selected;
    setAccounts(newAccounts);

    if (onSelectionChange) {
      onSelectionChange(newAccounts.filter(account => account.selected));
    }
  };

  const handleToggleAll = () => {
    const areAllSelected = accounts.every(account => account.selected);
    const newAccounts = accounts.map(account => ({
      ...account,
      selected: !areAllSelected
    }));
    setAccounts(newAccounts);

    if (onSelectionChange) {
      onSelectionChange(newAccounts.filter(account => account.selected));
    }
  };

  const getStatusIcon = (status: string): React.ReactElement => {
    switch (status) {
      case 'Analyzed':
        return <Icon as={FiCheckCircle} color="green.500" />;
      case 'In Progress':
        return <Icon as={FiClock} color="blue.500" />;
      default:
        return <Icon as={FiAlertCircle} color="gray.500" />;
    }
  };

  const filteredAccounts = accounts.filter(account =>
    account.id.toLowerCase().includes(searchQuery.toLowerCase()) ||
    account.ou.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const displayedAccounts = showAll ? filteredAccounts : filteredAccounts.slice(0, 5);
  const selectedCount = accounts.filter(account => account.selected).length;

  return (
    <Box
      borderWidth="1px"
      borderRadius="lg"
      bg="white"
      boxShadow="sm"
      overflow="hidden"
    >
      <Box bg="gray.50" px={4} py={3} borderBottomWidth="1px">
        <Flex justify="space-between" align="center">
          <Heading size="sm">SELECT ACCOUNTS TO ANALYZE</Heading>
          {selectedCount > 0 && (
            <Badge colorScheme="blue" fontSize="sm" py={1} px={2} borderRadius="md">
              {selectedCount} selected
            </Badge>
          )}
        </Flex>
      </Box>

      <Box px={4} py={3} borderBottomWidth="1px">
        <InputGroup>
          <InputLeftElement pointerEvents="none">
            <Icon as={FiSearch} color="gray.400" />
          </InputLeftElement>
          <Input
            placeholder="Search accounts..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            size="sm"
          />
        </InputGroup>
      </Box>

      <Box overflowX="auto">
        <Table variant="simple" size="sm">
          <Thead bg="gray.50">
            <Tr>
              <Th width="40px">
                <Checkbox
                  isChecked={accounts.length > 0 && accounts.every(account => account.selected)}
                  isIndeterminate={selectedCount > 0 && selectedCount < accounts.length}
                  onChange={handleToggleAll}
                />
              </Th>
              <Th>Account ID</Th>
              <Th>Organization</Th>
              <Th>Status</Th>
            </Tr>
          </Thead>
          <Tbody>
            {displayedAccounts.map((account, index) => (
              <Tr
                key={index}
                _hover={{ bg: "gray.50" }}
                cursor="pointer"
                onClick={() => handleToggleAccount(accounts.indexOf(account))}
              >
                <Td>
                  <Checkbox
                    isChecked={account.selected}
                    onChange={(e) => {
                      e.stopPropagation();
                      handleToggleAccount(accounts.indexOf(account));
                    }}
                  />
                </Td>
                <Td fontWeight="medium">{account.id}</Td>
                <Td>{account.ou}</Td>
                <Td>
                  <Flex align="center">
                    {getStatusIcon(account.status)}
                    <Text ml={2} fontSize="sm">{account.status}</Text>
                  </Flex>
                </Td>
              </Tr>
            ))}
          </Tbody>
        </Table>
      </Box>

      {filteredAccounts.length > 5 && (
        <Box px={4} py={2} borderTopWidth="1px" textAlign="right">
          <Button
            size="sm"
            variant="link"
            onClick={() => setShowAll(!showAll)}
            color="blue.600"
          >
            {showAll ? "Show Less" : `Show All (\${filteredAccounts.length})`}
          </Button>
        </Box>
      )}
    </Box>
  );
};

export default AccountSelector;
