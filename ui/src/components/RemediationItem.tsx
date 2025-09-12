import React, { useState } from 'react';
import {
  Box,
  Heading,
  Text,
  Button,
  Badge,
  Collapse,
  Flex,
  Code,
  Divider,
  Icon,
  HStack,
  Tooltip
} from '@chakra-ui/react';
import {
  FiChevronDown,
  FiChevronUp,
  FiAlertTriangle,
  FiAlertCircle,
  FiInfo,
  FiCopy,
  FiShield,
  FiDatabase
} from 'react-icons/fi';

interface RemediationItemData {
  id?: string;
  title?: string;
  description?: string;
  severity?: string;
  category?: string;
  type?: string;
  resource?: string;
  terraformCode?: string;
  instructions?: string;
  code?: string;
  language?: string;
  tags?: string[];
}

interface RemediationItemProps {
  item: RemediationItemData;
}

const RemediationItem: React.FC<RemediationItemProps> = ({ item }) => {
  const [isOpen, setIsOpen] = useState(false);
  const toggleOpen = () => setIsOpen(!isOpen);

  const {
    title = 'S3 Bucket Public Access',
    description = 'S3 buckets should not be publicly accessible as this poses a security risk.',
    severity = 'CRITICAL',
    type = 'Security',
    resource = 's3://webapp-assets-bucket',
    terraformCode = `resource "aws_s3_bucket_public_access_block" "example" {
  bucket = "webapp-assets-bucket"

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}`,
    instructions = `1. Apply the provided Terraform configuration to block public access
2. Verify the change took effect using AWS CLI or Console
3. Update bucket policies to ensure proper access controls`
  } = item || {};

  const getSeverityColor = (sev: string): string => {
    switch (sev) {
      case 'CRITICAL':
        return 'red';
      case 'HIGH':
        return 'orange';
      case 'MEDIUM':
        return 'yellow';
      case 'LOW':
        return 'green';
      default:
        return 'gray';
    }
  };

  const getSeverityIcon = (sev: string): React.ElementType => {
    switch (sev) {
      case 'CRITICAL':
        return FiAlertTriangle;
      case 'HIGH':
        return FiAlertCircle;
      case 'MEDIUM':
        return FiInfo;
      default:
        return FiInfo;
    }
  };

  const getTypeIcon = (typeVal: string): React.ElementType => {
    switch (typeVal) {
      case 'Security':
        return FiShield;
      case 'Compliance':
        return FiDatabase;
      default:
        return FiInfo;
    }
  };

  const handleCopyCode = () => {
    navigator.clipboard.writeText(terraformCode);

    // Could add a toast notification here
  };

  return (
    <Box
      borderWidth="1px"
      borderRadius="md"
      p={0}
      mb={4}
      bg="white"
      overflow="hidden"
      boxShadow="sm"
      borderLeftWidth="4px"
      borderLeftColor={`\${getSeverityColor(severity)}.500`}
    >
      <Flex
        p={4}
        justify="space-between"
        align="center"
        onClick={toggleOpen}
        cursor="pointer"
        bg={isOpen ? "gray.50" : "white"}
        _hover={{ bg: "gray.50" }}
      >
        <Flex align="center">
          <Icon
            as={getSeverityIcon(severity)}
            color={`\${getSeverityColor(severity)}.500`}
            boxSize={5}
            mr={3}
          />
          <Box>
            <Heading size="sm">{title}</Heading>
            <Text color="gray.600" fontSize="sm" mt={1}>{description}</Text>
          </Box>
        </Flex>
        <HStack spacing={3}>
          <Badge colorScheme={getSeverityColor(severity)}>
            {severity}
          </Badge>
          <Badge colorScheme="blue">
            <Flex align="center">
              <Icon as={getTypeIcon(type)} mr={1} boxSize="3" />
              {type}
            </Flex>
          </Badge>
          <Icon
            as={isOpen ? FiChevronUp : FiChevronDown}
            boxSize={5}
          />
        </HStack>
      </Flex>

      <Collapse in={isOpen} animateOpacity>
        <Box borderTopWidth="1px">
          <Box p={4}>
            <Text fontWeight="medium" mb={2}>Affected Resource:</Text>
            <Code p={2} borderRadius="md" fontSize="sm">{resource}</Code>
          </Box>

          <Box bg="gray.50" p={4} borderTopWidth="1px">
            <Flex justify="space-between" align="center" mb={2}>
              <Heading size="xs">Terraform Remediation</Heading>
              <Tooltip label="Copy to clipboard">
                <Button
                  size="xs"
                  leftIcon={<FiCopy />}
                  onClick={handleCopyCode}
                  variant="ghost"
                >
                  Copy
                </Button>
              </Tooltip>
            </Flex>
            <Code
              p={3}
              borderRadius="md"
              display="block"
              whiteSpace="pre"
              bg="gray.800"
              color="white"
              overflowX="auto"
              fontSize="sm"
            >
              {terraformCode}
            </Code>

            <Divider my={4} />

            <Heading size="xs" mb={2}>Implementation Steps</Heading>
            <Text fontSize="sm" whiteSpace="pre-wrap">{instructions}</Text>
          </Box>
        </Box>
      </Collapse>
    </Box>
  );
};

export default RemediationItem;
