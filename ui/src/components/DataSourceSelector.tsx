import React, { useState } from 'react';
import {
  Box,
  Heading,
  Stack,
  Checkbox,
  Flex,
  Icon,
  Text,
  Tooltip,
  Badge
} from '@chakra-ui/react';
import {
  FiHelpCircle,
  FiShield,
  FiDatabase,
  FiList,
  FiTag,
  FiCloudRain
} from 'react-icons/fi';

const initialDataSources = [
  {
    id: 'trusted-advisor',
    name: 'AWS Trusted Advisor',
    description: 'Best practice recommendations',
    icon: FiShield,
    selected: true
  },
  {
    id: 'config',
    name: 'AWS Config Conformance Pack',
    description: 'Configuration compliance rules',
    icon: FiList,
    selected: true
  },
  {
    id: 'cloudtrail',
    name: 'CloudTrail Logs',
    description: 'API activity logs',
    icon: FiCloudRain,
    selected: true
  },
  {
    id: 'security-hub',
    name: 'AWS Security Hub',
    description: 'Security findings',
    icon: FiDatabase,
    selected: false,
    badge: 'Premium'
  },
  {
    id: 'tagging',
    name: 'Resource Tagging Analysis',
    description: 'Tag compliance check',
    icon: FiTag,
    selected: true
  },
];

interface DataSource {
  id: string;
  name: string;
  description: string;
  icon: React.ElementType;
  selected: boolean;
  badge?: string;
}

interface DataSourceSelectorProps {
  onSelectionChange?: (selectedSources: DataSource[]) => void;
}

const DataSourceSelector: React.FC<DataSourceSelectorProps> = ({ onSelectionChange }) => {
  const [dataSources, setDataSources] = useState<DataSource[]>(initialDataSources);

  const handleToggleDataSource = (index: number): void => {
    const newDataSources = [...dataSources];
    newDataSources[index].selected = !newDataSources[index].selected;
    setDataSources(newDataSources);

    if (onSelectionChange) {
      onSelectionChange(newDataSources.filter(source => source.selected));
    }
  };

  return (
    <Box
      borderWidth="1px"
      borderRadius="lg"
      bg="white"
      boxShadow="sm"
      overflow="hidden"
    >
      <Box bg="gray.50" px={4} py={3} borderBottomWidth="1px">
        <Flex align="center" justify="space-between">
          <Heading size="sm">DATA SOURCES</Heading>
          <Tooltip label="Select data sources to include in your analysis">
            <Box cursor="help">
              <Icon as={FiHelpCircle} color="gray.500" />
            </Box>
          </Tooltip>
        </Flex>
      </Box>

      <Box p={4}>
        <Stack spacing={4}>
          {dataSources.map((source, index) => (
            <Flex
              key={index}
              justify="space-between"
              align="center"
              p={2}
              borderRadius="md"
              _hover={{ bg: "gray.50" }}
              cursor="pointer"
              onClick={() => handleToggleDataSource(index)}
            >
              <Flex align="center">
                <Icon
                  as={source.icon}
                  color={source.selected ? "blue.500" : "gray.400"}
                  boxSize={5}
                  mr={3}
                />
                <Box>
                  <Text fontWeight="medium">{source.name}</Text>
                  <Text fontSize="xs" color="gray.600">{source.description}</Text>
                </Box>
              </Flex>
              <Flex align="center">
                {source.badge && (
                  <Badge colorScheme="purple" mr={2}>
                    {source.badge}
                  </Badge>
                )}
                <Checkbox
                  isChecked={source.selected}
                  onChange={(e) => {
                    e.stopPropagation();
                    handleToggleDataSource(index);
                  }}
                  colorScheme="blue"
                />
              </Flex>
            </Flex>
          ))}
        </Stack>
      </Box>
    </Box>
  );
};

export default DataSourceSelector;
