import React from 'react';
import {
  Box,
  Flex,
  Text,
  HStack,
  useColorModeValue,
  Badge
} from '@chakra-ui/react';

const TopNavBar: React.FC = () => {
  const bgColor = useColorModeValue('white', 'gray.800');
  const borderColor = useColorModeValue('gray.200', 'gray.600');
  const textColor = useColorModeValue('gray.800', 'white');

  return (
    <Box
      bg={bgColor}
      borderBottom="1px"
      borderColor={borderColor}
      px={6}
      py={4}
      boxShadow="sm"
    >
      <Flex justify="space-between" align="center">
        <HStack spacing={4}>
          <Text
            fontSize="xl"
            fontWeight="bold"
            color="blue.600"
            letterSpacing="tight"
          >
            Code Converter
          </Text>
          <Badge colorScheme="blue" variant="subtle" fontSize="xs">
            v1.0
          </Badge>
        </HStack>

        <HStack spacing={4}>
          <Text fontSize="sm" color={textColor} opacity={0.7}>
            Powered by AWS
          </Text>
        </HStack>
      </Flex>
    </Box>
  );
};

export default TopNavBar;
