import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Text,
  VStack,
  HStack,
  Spinner,
  Alert,
  AlertIcon,
  Select,
  useToast,
  Card,
  CardBody,
  CardHeader,
  Heading,
  Badge,
  Divider
} from '@chakra-ui/react';
import { FiRefreshCw, FiFile } from 'react-icons/fi';
import { listFiles } from '../utils/api';

interface FileBrowserProps {
  onFileSelect?: (filename: string) => void;
}

const FileBrowser: React.FC<FileBrowserProps> = ({ onFileSelect }) => {
  const [files, setFiles] = useState<string[]>([]);
  const [selectedFile, setSelectedFile] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string>('');
  const toast = useToast();

  const loadFiles = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await listFiles();

      // Handle the Lambda response format which returns { files: [...] }
      if (response.files && Array.isArray(response.files)) {
        setFiles(response.files);
        if (response.files.length === 0) {
          toast({
            title: 'No files found',
            description: 'The S3 bucket appears to be empty or you may not have access.',
            status: 'info',
            duration: 3000,
            isClosable: true,
          });
        }
      } else {
        setFiles([]);
        setError('Unexpected response format from server');
      }
    } catch (err: any) {
      console.error('Error loading files:', err);
      const errorMessage = err.response?.data?.error || err.message || 'Failed to load files';
      setError(errorMessage);
      setFiles([]);

      toast({
        title: 'Error loading files',
        description: errorMessage,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadFiles();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleFileSelect = (filename: string) => {
    setSelectedFile(filename);
    if (onFileSelect) {
      onFileSelect(filename);
    }
  };

  const handleRefresh = () => {
    loadFiles();
    toast({
      title: 'Refreshing files',
      description: 'Loading latest files from S3...',
      status: 'info',
      duration: 2000,
      isClosable: true,
    });
  };

  return (
    <Card>
      <CardHeader>
        <HStack justify="space-between">
          <VStack align="start" spacing={1}>
            <Heading size="md">S3 File Browser</Heading>
            <HStack>
              <Badge colorScheme="blue" variant="subtle">
                {files.length} files
              </Badge>
              {selectedFile && (
                <Badge colorScheme="green" variant="subtle">
                  Selected: {selectedFile}
                </Badge>
              )}
            </HStack>
          </VStack>

          <Button
            leftIcon={<FiRefreshCw />}
            onClick={handleRefresh}
            isLoading={loading}
            size="sm"
            colorScheme="blue"
            variant="outline"
          >
            Refresh
          </Button>
        </HStack>
      </CardHeader>

      <CardBody>
        {error && (
          <Alert status="error" mb={4} borderRadius="md">
            <AlertIcon />
            <Box>
              <Text fontWeight="bold">Error loading files</Text>
              <Text fontSize="sm">{error}</Text>
            </Box>
          </Alert>
        )}

        {loading ? (
          <VStack py={8} spacing={4}>
            <Spinner size="lg" color="blue.500" />
            <Text color="gray.600">Loading files from S3...</Text>
          </VStack>
        ) : files.length === 0 ? (
          <VStack py={8} spacing={4}>
            <FiFile size={48} color="gray" />
            <Text color="gray.500" textAlign="center">
              No files found in the S3 bucket
            </Text>
            <Text fontSize="sm" color="gray.400" textAlign="center">
              Make sure files are uploaded to the bucket and you have proper permissions
            </Text>
          </VStack>
        ) : (
          <VStack spacing={4} align="stretch">
            <Text fontSize="sm" color="gray.600">
              Select a file from the dropdown below:
            </Text>

            <Select
              placeholder="Choose a file..."
              value={selectedFile}
              onChange={(e) => handleFileSelect(e.target.value)}
              size="lg"
              focusBorderColor="blue.500"
            >
              {files.map((filename, index) => (
                <option key={index} value={filename}>
                  {filename}
                </option>
              ))}
            </Select>

            {selectedFile && (
              <>
                <Divider />
                <Box bg="blue.50" p={4} borderRadius="md">
                  <Text fontSize="sm" color="blue.800" fontWeight="medium">
                    Selected File:
                  </Text>
                  <Text fontSize="lg" color="blue.900" fontWeight="bold">
                    {selectedFile}
                  </Text>
                </Box>
              </>
            )}
          </VStack>
        )}
      </CardBody>
    </Card>
  );
};

export default FileBrowser;
