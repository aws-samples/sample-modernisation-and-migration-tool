import React from 'react';
import {
  Box,
  Text,
  Heading,
  // VStack,
  HStack,
  Grid,
  GridItem,
  Icon
} from '@chakra-ui/react';
import { FiUser, FiCalendar, FiGlobe, FiMail, FiHash } from 'react-icons/fi';

interface AccountSummaryData {
  id?: string;
  organization?: string;
  region?: string;
  created?: string;
  owner?: string;
  ownerEmail?: string;
}

interface AccountSummaryProps {
  account?: AccountSummaryData;
}

const AccountSummary: React.FC<AccountSummaryProps> = ({ account }) => {
  const {
    id = 'WebApp-987654321',
    organization = 'Legacy OU',
    region = 'eu-west-1 (Primary)',
    created = '2021-06-12',
    owner = 'John Smith',
    ownerEmail = 'j.smith@informa.com'
  } = account || {};

  return (
    <Box
      borderWidth="1px"
      borderRadius="lg"
      bg="white"
      boxShadow="sm"
      overflow="hidden"
    >
      <Box bg="gray.50" px={4} py={3} borderBottomWidth="1px">
        <Heading size="sm">ACCOUNT SUMMARY</Heading>
      </Box>

      <Box p={4}>
        <Grid templateColumns="1fr" gap={3}>
          <GridItem>
            <HStack>
              <Box
                minW="32px"
                display="flex"
                alignItems="center"
                justifyContent="center"
              >
                <Icon as={FiHash} color="gray.500" />
              </Box>
              <Box>
                <Text fontSize="xs" color="gray.500">Account ID</Text>
                <Text fontWeight="medium">{id}</Text>
              </Box>
            </HStack>
          </GridItem>

          <GridItem>
            <HStack>
              <Box
                minW="32px"
                display="flex"
                alignItems="center"
                justifyContent="center"
              >
                <Icon as={FiGlobe} color="gray.500" />
              </Box>
              <Box>
                <Text fontSize="xs" color="gray.500">Organization</Text>
                <Text fontWeight="medium">{organization}</Text>
              </Box>
            </HStack>
          </GridItem>

          <GridItem>
            <HStack>
              <Box
                minW="32px"
                display="flex"
                alignItems="center"
                justifyContent="center"
              >
                <Icon as={FiGlobe} color="gray.500" />
              </Box>
              <Box>
                <Text fontSize="xs" color="gray.500">Region</Text>
                <Text fontWeight="medium">{region}</Text>
              </Box>
            </HStack>
          </GridItem>

          <GridItem>
            <HStack>
              <Box
                minW="32px"
                display="flex"
                alignItems="center"
                justifyContent="center"
              >
                <Icon as={FiCalendar} color="gray.500" />
              </Box>
              <Box>
                <Text fontSize="xs" color="gray.500">Created</Text>
                <Text fontWeight="medium">{created}</Text>
              </Box>
            </HStack>
          </GridItem>

          <GridItem>
            <HStack>
              <Box
                minW="32px"
                display="flex"
                alignItems="center"
                justifyContent="center"
              >
                <Icon as={FiUser} color="gray.500" />
              </Box>
              <Box>
                <Text fontSize="xs" color="gray.500">Owner</Text>
                <Text fontWeight="medium">{owner}</Text>
              </Box>
            </HStack>
          </GridItem>

          <GridItem>
            <HStack>
              <Box
                minW="32px"
                display="flex"
                alignItems="center"
                justifyContent="center"
              >
                <Icon as={FiMail} color="gray.500" />
              </Box>
              <Box>
                <Text fontSize="xs" color="gray.500">Owner Email</Text>
                <Text fontWeight="medium">{ownerEmail}</Text>
              </Box>
            </HStack>
          </GridItem>
        </Grid>
      </Box>
    </Box>
  );
};

export default AccountSummary;
