import React from 'react';
import {
  Box,
  Text,
  Heading,
  VStack,
  HStack,
  Badge,
  Icon
} from '@chakra-ui/react';
import { WarningTwoIcon, WarningIcon, InfoIcon, CheckIcon } from '@chakra-ui/icons';

interface ComplianceStatusData {
  criticalIssues?: number;
  highRiskItems?: number;
  mediumRiskItems?: number;
  lowRiskItems?: number;
  compliantItems?: number;
  passedChecks?: number;
  overallRisk?: string;
}

interface ComplianceStatusProps {
  status?: ComplianceStatusData;
}

const ComplianceStatus: React.FC<ComplianceStatusProps> = ({ status }) => {
  const {
    criticalIssues = 12,
    highRiskItems = 8,
    mediumRiskItems = 5,
    passedChecks = 24,
    overallRisk = 'HIGH RISK'
  } = status || {};

  const getBadgeColor = (risk: string): string => {
    switch (risk) {
      case 'HIGH RISK':
        return 'red';
      case 'MEDIUM RISK':
        return 'orange';
      case 'LOW RISK':
        return 'yellow';
      case 'COMPLIANT':
        return 'green';
      default:
        return 'gray';
    }
  };

  return (
    <Box borderWidth="1px" borderRadius="lg" p={4}>
      <Heading size="sm" mb={4}>COMPLIANCE STATUS</Heading>

      <VStack align="stretch" spacing={3}>
        <HStack>
          <Icon as={WarningTwoIcon} color="red" />
          <Text>{criticalIssues} Critical Issues</Text>
        </HStack>
        <HStack>
          <Icon as={WarningIcon} color="orange" />
          <Text>{highRiskItems} High Risk Items</Text>
        </HStack>
        <HStack>
          <Icon as={InfoIcon} color="blue" />
          <Text>{mediumRiskItems} Medium Risk Items</Text>
        </HStack>
        <HStack>
          <Icon as={CheckIcon} color="green" />
          <Text>{passedChecks} Passed Checks</Text>
        </HStack>

        <HStack justify="center" pt={3}>
          <Text fontWeight="bold">Overall:</Text>
          <Badge colorScheme={getBadgeColor(overallRisk)} fontSize="md" p={1}>
            {overallRisk}
          </Badge>
        </HStack>
      </VStack>
    </Box>
  );
};

export default ComplianceStatus;
