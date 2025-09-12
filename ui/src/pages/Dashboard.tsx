import React, { useState, useEffect } from 'react';
import { connectWebSocket, registerMessageHandler, sendWebSocketMessage } from '../api/websocket';
import { listFiles, getPresignedUrl, downloadFileWithPresignedUrl, getApiClient } from '../utils/api';
import FileBrowser from '../components/FileBrowser';
import * as XLSX from 'xlsx';

import {
  Box,
  Flex,
  Heading,
  Text,
  Progress,
  HStack,
  VStack,
  Icon,
  Container,
  SimpleGrid,
  Select,
  Button,
  useToast,
  Textarea,
  FormControl,
  FormLabel,
  Radio,
  RadioGroup,
  Stack,
  Table,
  Thead,
  Tbody,
  Tr,
  Th,
  Td,
  TableContainer,
  Checkbox,
  CheckboxGroup,
  Input
} from '@chakra-ui/react';
import {
  InfoIcon,
  CheckCircleIcon,
  TimeIcon,
  WarningIcon,
  CheckIcon,
  EditIcon,
  StarIcon
} from '@chakra-ui/icons';

import { BEDROCK_MODELS, MODEL_NAMES, DEFAULT_MODEL } from '../models';

// Type definitions
interface StatCardProps {
  title: string;
  value: string | number;
  icon: React.ElementType;
  color: string;
}

// AWS configuration
const region = process.env.REACT_APP_AWS_REGION || 'us-east-1';
const lambdaFunction = 'pass-mig-generate-passport';
const wsApiEndpoint = process.env.REACT_APP_WS_API_URI || 'wss://example.execute-api.us-east-1.amazonaws.com/prod';
const apiUri = 'https://mbmn0katk1.execute-api.us-east-1.amazonaws.com';

const StatCard: React.FC<StatCardProps> = ({ title, value, icon, color }) => {
  return (
    <Box
      borderWidth="1px"
      borderColor="gray.200"
      borderRadius="md"
      p={5}
      bg="white"
      boxShadow="sm"
      position="relative"
      overflow="hidden"
    >
      <Text color="gray.600" fontSize="sm">
        {title}
      </Text>
      <Text color={color || "gray.800"} fontSize="4xl" fontWeight="bold" my={2}>
        {value}
      </Text>
      <Box position="absolute" right={4} top={4} opacity={0.8}>
        <Icon as={icon} boxSize={6} color={color || "gray.400"} />
      </Box>
    </Box>
  );
};

const Dashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [s3Objects, setS3Objects] = useState<any[]>([]);
  const [selectedObject, setSelectedObject] = useState('');
  const [selectedModel, setSelectedModel] = useState(DEFAULT_MODEL);
  const [isLoading, setIsLoading] = useState(false);
  const [streamedThoughts, setStreamedThoughts] = useState('');
  const [streamingEvents, setStreamingEvents] = useState<any[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState('');
  const streamContainerRef = React.useRef<HTMLDivElement>(null);
  const toast = useToast();
  
  // Evaluate tab state
  const [selectedPassport, setSelectedPassport] = useState('');
  const [completedPassports, setCompletedPassports] = useState<string[]>([]);
  const [sheetNames, setSheetNames] = useState<string[]>([]);
  const [selectedSheet, setSelectedSheet] = useState('');
  const [sheetData, setSheetData] = useState<any[]>([]);
  const [humanSheetData, setHumanSheetData] = useState<any[]>([]);
  const [humanSheetNames, setHumanSheetNames] = useState<string[]>([]);
  const [selectedHumanSheet, setSelectedHumanSheet] = useState('');
  
  // Upload tab sheet selection state
  const [uploadSheetNames, setUploadSheetNames] = useState<string[]>([]);
  const [selectedSheets, setSelectedSheets] = useState<string[]>([]);
  const [accountNumber, setAccountNumber] = useState('');

  // WebSocket state
  const [wsConnected, setWsConnected] = useState<boolean>(false);
  const [lastMessage, setLastMessage] = useState<{ data: string } | null>(null);
  const [evaluationResult, setEvaluationResult] = useState<{similarity_score: number, explanation: string} | null>(null);
  
  // Step Function progress state
  const [stepFunctionStatus, setStepFunctionStatus] = useState<{
    isRunning: boolean;
    currentStep: string;
    completedSteps: string[];
    totalSteps: number;
    executionArn?: string;
    accountNumber?: string;
  }>({ isRunning: false, currentStep: '', completedSteps: [], totalSteps: 9 });

  useEffect(() => {
    // Fetch S3 objects when component mounts
    fetchS3Objects();
    
    // Fetch completed passports
    fetchCompletedPassports();

    // Cleanup function - don't close WebSocket on component unmount
    // as it should persist across navigation
    return () => {
      // Only clear local state, don't close WebSocket
      setWsConnected(false);
      setIsStreaming(false);
      setStreamedThoughts('');
      setStreamingEvents([]);
    };
  }, []);
  
  // Effect to update selected passport when tab changes to evaluate or when selectedObject changes
  useEffect(() => {
    if (activeTab === 'evaluate') {
      fetchCompletedPassports();
    }
  }, [activeTab, selectedObject]);
  
  // Effect to fetch sheet names when selectedPassport changes
  useEffect(() => {
    if (selectedPassport) {
      fetchSheetNames();
    } else {
      setSheetNames([]);
      setSelectedSheet('');
    }
  }, [selectedPassport]);
  
  // Effect to fetch sheet names when selectedObject changes in upload tab
  useEffect(() => {
    if (selectedObject && activeTab === 'upload') {
      fetchUploadSheetNames();
    } else {
      setUploadSheetNames([]);
      setSelectedSheets([]);
    }
  }, [selectedObject, activeTab]);
  
  // Fetch completed passports from S3
  const fetchCompletedPassports = async () => {
    try {
      const data = await listFiles('GenAI data/completed_passports');
      const files = data.files || [];
      
      // Filter files to only include Excel files
      const filteredFiles = files.filter((file: string) => {
        return file.endsWith('.xlsx');
      });
      
      console.log('Completed passports:', filteredFiles);
      setCompletedPassports(filteredFiles);
      
      // If there's a selected object in the upload tab, try to find the matching completed passport
      if (selectedObject) {
        const matchingPassport = filteredFiles.find((file: string) => file === selectedObject);
        if (matchingPassport) {
          setSelectedPassport(matchingPassport);
          console.log(`Auto-selected matching passport: ${matchingPassport}`);
        }
      }
    } catch (error: any) {
      console.error('Error fetching completed passports:', error);
      const errorMessage = error?.response?.status === 403 
        ? 'Access denied to completed passports folder'
        : error?.response?.status === 404
        ? 'Completed passports folder not found'
        : error?.message || 'Failed to load completed passports';
      
      toast({
        title: 'Error Loading Passports',
        description: errorMessage,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
      setCompletedPassports([]);
    }
  };
  
  // Fetch sheet names from the selected Excel file
  const fetchSheetNames = async () => {
    if (!selectedPassport) return;
    
    try {
      setIsLoading(true);
      
      // Construct the S3 path for the file
      const s3Path = `GenAI data/completed_passports/${selectedPassport}`;
      
      try {
        // Get a presigned URL for the Excel file
        console.log(`Getting presigned URL for: ${s3Path}`);
        const presignedUrl = await getPresignedUrl(s3Path);
        
        // Download the Excel file using the presigned URL
        console.log(`Downloading Excel file using presigned URL`);
        const arrayBuffer = await downloadFileWithPresignedUrl(presignedUrl);
        
        // Validate file size
        if (arrayBuffer.byteLength === 0) {
          throw new Error('Downloaded file is empty');
        }
        
        // Parse the Excel file using SheetJS
        const wb = XLSX.read(arrayBuffer, { type: 'array' });
        
        // Extract sheet names
        const sheetNames = wb.SheetNames;
        
        if (sheetNames.length === 0) {
          throw new Error('Excel file contains no sheets');
        }
        
        setSheetNames(sheetNames);
        setSelectedSheet(sheetNames[0]);
        
        console.log(`Fetched sheet names for ${selectedPassport}:`, sheetNames);
      } catch (downloadError: any) {
        console.error('Error downloading Excel file:', downloadError);
        
        // If download fails, set empty sheet names
        setSheetNames([]);
        setSelectedSheet('');
        
        let errorMessage = `Could not load ${selectedPassport}`;
        if (downloadError?.response?.status === 404) {
          errorMessage = `File ${selectedPassport} not found in S3`;
        } else if (downloadError?.response?.status === 403) {
          errorMessage = `Access denied to file ${selectedPassport}`;
        } else if (downloadError?.message?.includes('empty')) {
          errorMessage = `File ${selectedPassport} is empty or corrupted`;
        } else if (downloadError?.message?.includes('no sheets')) {
          errorMessage = `File ${selectedPassport} contains no valid sheets`;
        } else if (downloadError?.message) {
          errorMessage = downloadError.message;
        }
        
        toast({
          title: 'File Load Error',
          description: errorMessage,
          status: 'error',
          duration: 5000,
          isClosable: true,
        });
        return; // Exit early on error
      }
    
    } catch (error) {
      console.error('Error fetching sheet names:', error);
      toast({
        title: 'Error',
        description: 'Failed to load sheet names from the Excel file',
        status: 'error',
        duration: 3000,
        isClosable: true,
      });
    } finally {
      setIsLoading(false);
    }
  };
  
  // Fetch sheet names for upload tab
  const fetchUploadSheetNames = async () => {
    if (!selectedObject) return;
    
    const predefinedSheets = ['Account Info', 'Pre-Migration Checks', 'tenable', 'ta', 'ssm', 'cs', 'conformance', 'eol', 'd4c'];
    
    setUploadSheetNames(predefinedSheets);
    setSelectedSheets(predefinedSheets);
  };
  
  // Handle view passport
  const handleViewPassport = () => {
    if (!selectedPassport) {
      toast({
        title: 'Selection Required',
        description: 'Please select a passport to view',
        status: 'warning',
        duration: 3000,
        isClosable: true,
      });
      return;
    }
    
    // Fetch sheet names when a passport is selected for viewing
    fetchSheetNames();

    // Log the selected passport
    console.log('Viewing passport:', selectedPassport, 'Sheet:', selectedSheet);

    toast({
      title: 'Passport Selected',
      description: `Viewing passport: ${selectedPassport}${selectedSheet ? `, Sheet: ${selectedSheet}` : ''}`,
      status: 'success',
      duration: 3000,
      isClosable: true,
    });
  };
  
  // View sheet data
  const viewSheetData = async () => {
    if (!selectedPassport || !selectedSheet) {
      toast({
        title: 'Selection Required',
        description: 'Please select both a passport and a sheet',
        status: 'warning',
        duration: 3000,
        isClosable: true,
      });
      return;
    }
    
    try {
      setIsLoading(true);
      setSheetData([]); // Clear previous data
      setHumanSheetData([]); // Clear previous human data
      
      // Extract account ID from selected passport filename (remove .xlsx extension)
      const accountId = selectedPassport.replace('.xlsx', '');
      
      // Construct the S3 paths
      const aiPath = `GenAI data/completed_passports/${selectedPassport}`;
      
      try {
        // Get a presigned URL for the AI-generated Excel file
        console.log(`Getting presigned URL for AI file: ${aiPath}`);
        const aiPresignedUrl = await getPresignedUrl(aiPath);
        
        // Download the AI-generated Excel file
        console.log(`Downloading AI Excel file`);
        const aiArrayBuffer = await downloadFileWithPresignedUrl(aiPresignedUrl);
        
        // Parse the AI-generated Excel file
        const aiWb = XLSX.read(aiArrayBuffer, { type: 'array' });
        
        // Get the selected sheet from AI file
        const aiWs = aiWb.Sheets[selectedSheet];
        
        if (!aiWs) {
          throw new Error(`Sheet ${selectedSheet} not found in AI workbook`);
        }
        
        // Convert AI sheet to JSON
        const aiData = XLSX.utils.sheet_to_json(aiWs);
        
        // Store the AI data in state
        setSheetData(aiData);
        
        // Try to find and load the human-generated file by account ID
        try {
          // List files in human_generated_passports folder
          const humanFiles = await listFiles('GenAI data/human_generated_passports');
          
          if (!humanFiles.files || humanFiles.files.length === 0) {
            console.log('No files found in human_generated_passports folder');
            toast({
              title: 'Partial Data Loaded',
              description: `Loaded AI data only. Human-generated passports folder is empty.`,
              status: 'warning',
              duration: 3000,
              isClosable: true,
            });
            return;
          }
          
          // Find file that contains the account ID in its name
          const matchingHumanFile = humanFiles.files.find((file: string) => 
            file.includes(accountId) && file.endsWith('.xlsx')
          );
          
          if (matchingHumanFile) {
            const humanPath = `GenAI data/human_generated_passports/${matchingHumanFile}`;
            console.log(`Found matching human file: ${matchingHumanFile}`);
            
            try {
              // Get a presigned URL for the human-generated Excel file
              console.log(`Getting presigned URL for human file: ${humanPath}`);
              const humanPresignedUrl = await getPresignedUrl(humanPath);
              
              // Download the human-generated Excel file
              console.log(`Downloading human Excel file`);
              const humanArrayBuffer = await downloadFileWithPresignedUrl(humanPresignedUrl);
              
              // Validate human file
              if (humanArrayBuffer.byteLength === 0) {
                throw new Error('Human-generated file is empty');
              }
              
              // Parse the human-generated Excel file
              const humanWb = XLSX.read(humanArrayBuffer, { type: 'array' });
              
              if (humanWb.SheetNames.length === 0) {
                throw new Error('Human-generated file contains no sheets');
              }
              
              // Store human sheet names
              setHumanSheetNames(humanWb.SheetNames);
              
              // Try to get the same sheet name from human file
              if (humanWb.SheetNames.includes(selectedSheet)) {
                setSelectedHumanSheet(selectedSheet);
                const humanWs = humanWb.Sheets[selectedSheet];
                const humanData = XLSX.utils.sheet_to_json(humanWs);
                setHumanSheetData(humanData);
              } else if (humanWb.SheetNames.length > 0) {
                // If sheet name doesn't match, use the first sheet
                const firstSheet = humanWb.SheetNames[0];
                setSelectedHumanSheet(firstSheet);
                const humanWs = humanWb.Sheets[firstSheet];
                const humanData = XLSX.utils.sheet_to_json(humanWs);
                setHumanSheetData(humanData);
              }
              
              toast({
                title: 'Data Loaded',
                description: `Loaded both AI and human-generated data (${matchingHumanFile})`,
                status: 'success',
                duration: 3000,
                isClosable: true,
              });
            } catch (humanFileError: any) {
              console.error('Error downloading human file:', humanFileError);
              let errorMsg = 'Error loading human-generated file';
              if (humanFileError?.response?.status === 404) {
                errorMsg = 'Human-generated file not found in S3';
              } else if (humanFileError?.response?.status === 403) {
                errorMsg = 'Access denied to human-generated file';
              } else if (humanFileError?.message) {
                errorMsg = humanFileError.message;
              }
              
              toast({
                title: 'Partial Data Loaded',
                description: `Loaded AI data only. ${errorMsg}`,
                status: 'warning',
                duration: 3000,
                isClosable: true,
              });
            }
          } else {
            console.log(`No human-generated file found for account ID: ${accountId}`);
            toast({
              title: 'Partial Data Loaded',
              description: `Loaded AI data only. No human-generated file found for account ${accountId}.`,
              status: 'warning',
              duration: 3000,
              isClosable: true,
            });
          }
        } catch (humanError: any) {
          console.error('Error accessing human-generated files:', humanError);
          let errorMsg = 'Error accessing human-generated files';
          if (humanError?.response?.status === 403) {
            errorMsg = 'Access denied to human-generated passports folder';
          } else if (humanError?.response?.status === 404) {
            errorMsg = 'Human-generated passports folder not found';
          } else if (humanError?.message) {
            errorMsg = humanError.message;
          }
          
          toast({
            title: 'Partial Data Loaded',
            description: `Loaded AI data only. ${errorMsg}`,
            status: 'warning',
            duration: 3000,
            isClosable: true,
          });
        }
      } catch (error) {
        console.error('Error loading sheet data:', error);
        toast({
          title: 'Error',
          description: 'Failed to load sheet data from the Excel file',
          status: 'error',
          duration: 3000,
          isClosable: true,
        });
      }
    } finally {
      setIsLoading(false);
    }
  };

  const fetchS3Objects = async () => {
    try {
      setIsLoading(true);

      // Use the proper API utility function to list files
      const data = await listFiles('');

      // The listFiles function returns { files: [...] } format
      const files = data.files || [];
      
      // Log files to see what we're working with
      console.log('Files from S3:', files);
      
      // Filter files to only include Excel files
      const filteredFiles = files.filter((file: string) => {
        return file.endsWith('.xlsx');
      });
      
      console.log('Filtered files:', filteredFiles);

      setS3Objects(filteredFiles);
      
      if (filteredFiles.length === 0) {
        toast({
          title: 'No Files Found',
          description: 'No Excel files found in the passports folder',
          status: 'info',
          duration: 3000,
          isClosable: true,
        });
      }
    } catch (error: any) {
      console.error('Error fetching S3 objects:', error);
      
      let errorMessage = 'Failed to load files from S3';
      if (error?.response?.status === 403) {
        errorMessage = 'Access denied to S3 bucket. Please check permissions.';
      } else if (error?.response?.status === 404) {
        errorMessage = 'S3 bucket or folder not found.';
      } else if (error?.code === 'NetworkError') {
        errorMessage = 'Network error. Please check your connection.';
      } else if (error?.message) {
        errorMessage = error.message;
      }
      
      toast({
        title: 'S3 Load Error',
        description: errorMessage,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
      setS3Objects([]);
    } finally {
      setIsLoading(false);
    }
  };

  // Poll Step Function status with comprehensive debugging
  const pollStepFunctionStatus = async (executionArn: string) => {
    console.log('🔄 Starting Step Function status poll...');
    console.log('📋 Execution ARN:', executionArn);
    console.log('🌐 API URI:', apiUri);
    
    try {
      console.log('🔑 Getting API client...');
      const apiClient = await getApiClient();
      console.log('✅ API client obtained successfully');
      
      const encodedArn = encodeURIComponent(executionArn);
      const requestUrl = `/stepfunction/status/${encodedArn}`;
      console.log('📡 Making request to:', requestUrl);
      console.log('🔗 Full URL would be:', `${apiUri}${requestUrl}`);
      
      console.log('⏳ Sending GET request...');
      const startTime = Date.now();
      
      const response = await apiClient.get(requestUrl);
      const endTime = Date.now();
      
      console.log('✅ Response received in', endTime - startTime, 'ms');
      console.log('📊 Response status:', response.status);
      console.log('📄 Response headers:', response.headers);
      console.log('💾 Response data:', response.data);
      
      const status = response.data;
      
      console.log('🔍 Parsed status:', {
        status: status.status,
        currentStep: status.currentStep,
        completedSteps: status.completedSteps,
        error: status.error
      });
      
      setStepFunctionStatus(prev => ({
        ...prev,
        currentStep: status.currentStep || prev.currentStep,
        completedSteps: status.completedSteps || prev.completedSteps,
        isRunning: status.status === 'RUNNING'
      }));
      
      if (status.status === 'SUCCEEDED') {
        console.log('🎉 Step Function completed successfully!');
        setIsLoading(false);
        setStepFunctionStatus(prev => ({ ...prev, isRunning: false }));
        toast({
          title: 'Processing Complete',
          description: 'All passport sheets have been processed successfully',
          status: 'success',
          duration: 5000,
          isClosable: true,
        });
        fetchCompletedPassports();
        return false; // Stop polling
      } else if (status.status === 'FAILED') {
        console.log('❌ Step Function failed:', status.error);
        setIsLoading(false);
        setStepFunctionStatus(prev => ({ ...prev, isRunning: false }));
        toast({
          title: 'Processing Failed',
          description: status.error || 'Step Function execution failed',
          status: 'error',
          duration: 5000,
          isClosable: true,
        });
        return false; // Stop polling
      } else if (status.status === 'RUNNING') {
        console.log('⚡ Step Function still running, will continue polling...');
      } else {
        console.log('❓ Unknown status:', status.status);
      }
      
      return true; // Continue polling
    } catch (error: any) {
      console.error('❌ Error polling Step Function status:');
      console.error('Error object:', error);
      
      if (error.response) {
        console.error('📡 Response error details:');
        console.error('Status:', error.response.status);
        console.error('Headers:', error.response.headers);
        console.error('Data:', error.response.data);
      } else if (error.request) {
        console.error('📡 Request error - no response received:');
        console.error('Request:', error.request);
      } else {
        console.error('⚙️ Setup error:', error.message);
      }
      
      console.error('Config:', error.config);
      
      // Show error toast for debugging
      toast({
        title: 'Polling Error',
        description: `Failed to poll status: ${error.message || 'Unknown error'}`,
        status: 'warning',
        duration: 3000,
        isClosable: true,
      });
      
      return true; // Continue polling despite error
    }
  };

  const handleCreatePassport = async () => {
    if (!accountNumber.trim()) {
      toast({
        title: 'Account Number Required',
        description: 'Please enter an account number',
        status: 'warning',
        duration: 3000,
        isClosable: true,
      });
      return;
    }

    try {
      setIsLoading(true);
      setStepFunctionStatus({
        isRunning: true,
        currentStep: 'Initializing...',
        completedSteps: [],
        totalSteps: 9,
        accountNumber: accountNumber
      });

      // Start Step Function via authenticated API
      const apiClient = await getApiClient();
      const response = await apiClient.post('/stepfunction', {
        account_id: accountNumber,
        model_params: {
          model_id: selectedModel,
          temperature: 0.7
        }
      });

      const result = response.data;
      const executionArn = result.executionArn;
      console.log('Step Function started:', result);

      setStepFunctionStatus(prev => ({
        ...prev,
        executionArn,
        currentStep: 'Processing sheets...',
        accountNumber: accountNumber
      }));

      toast({
        title: 'Processing Started',
        description: 'Step Function execution started for parallel processing',
        status: 'info',
        duration: 3000,
        isClosable: true,
      });

      // Start polling for status updates with debugging
      console.log('🚀 Setting up polling interval for execution:', executionArn);
      let pollCount = 0;
      
      const pollInterval = setInterval(async () => {
        pollCount++;
        console.log(`🔄 Poll attempt #${pollCount} at ${new Date().toISOString()}`);
        
        const shouldContinue = await pollStepFunctionStatus(executionArn);
        
        if (!shouldContinue) {
          console.log('🛑 Stopping polling - execution completed');
          clearInterval(pollInterval);
        } else {
          console.log('⏭️ Continuing polling - execution still running');
        }
      }, 5000); // Poll every 5 seconds
      
      console.log('⏰ Polling interval set up, will poll every 5 seconds');

      // Cleanup interval after 30 minutes max
      setTimeout(() => {
        clearInterval(pollInterval);
        if (stepFunctionStatus.isRunning) {
          setIsLoading(false);
          setStepFunctionStatus(prev => ({ ...prev, isRunning: false }));
          toast({
            title: 'Timeout',
            description: 'Processing is taking longer than expected. Please check manually.',
            status: 'warning',
            duration: 5000,
            isClosable: true,
          });
        }
      }, 1800000); // 30 minutes

    } catch (error) {
      console.error('Error creating passport:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error occurred';
      toast({
        title: 'Error',
        description: 'Failed to create passport: ' + errorMessage,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
      setIsLoading(false);
      setStepFunctionStatus(prev => ({ ...prev, isRunning: false }));
    }
  };
  
  // Handle evaluate passport
  const handleEvaluatePassport = async () => {
    if (!selectedPassport || !selectedSheet) {
      toast({
        title: 'Selection Required',
        description: 'Please select both a passport and a sheet',
        status: 'warning',
        duration: 3000,
        isClosable: true,
      });
      return;
    }
    
    // First make sure we have both AI and human data loaded
    if (sheetData.length === 0 || humanSheetData.length === 0) {
      await viewSheetData();
    }
    
    if (sheetData.length === 0) {
      toast({
        title: 'Missing Data',
        description: 'AI-generated data is required for evaluation',
        status: 'error',
        duration: 3000,
        isClosable: true,
      });
      return;
    }
    
    try {
      setIsLoading(true);
      setIsStreaming(true);
      setStreamedThoughts('');
      setStreamingEvents([]);
      
      // Generate a unique session ID for this request
      const newSessionId = `evaluate-${Date.now()}-${Math.random().toString(36).substring(2, 10)}`;
      setSessionId(newSessionId);
      
      // Log the session ID for debugging
      console.log(`Generated evaluation session ID: ${newSessionId}`);
      
      // Connect to WebSocket first
      await connectWebSocket(newSessionId);
      
      // Extract account ID from selected passport filename
      const accountId = selectedPassport.replace('.xlsx', '');
      
      // Construct S3 paths
      const aiS3Path = `GenAI data/completed_passports/${selectedPassport}`;
      
      // Find matching human-generated file
      let humanS3Path = '';
      try {
        const humanFiles = await listFiles('GenAI data/human_generated_passports');
        if (humanFiles.files && humanFiles.files.length > 0) {
          const matchingHumanFile = humanFiles.files.find((file: string) => 
            file.includes(accountId) && file.endsWith('.xlsx')
          );
          if (matchingHumanFile) {
            humanS3Path = `GenAI data/human_generated_passports/${matchingHumanFile}`;
          }
        }
      } catch (error: any) {
        console.warn('Could not access human-generated files:', error);
        if (error?.response?.status === 403) {
          console.warn('Access denied to human-generated passports folder');
        } else if (error?.response?.status === 404) {
          console.warn('Human-generated passports folder not found');
        }
      }
      
      // Send evaluate message through WebSocket
      const evaluateMessage = {
        action: 'evaluate',
        session_id: newSessionId,
        model_params: {
          model_id: selectedModel,
          output_length: 2000,
          temperature: 0.0,
          stream: true
        },
        ai_s3_path: aiS3Path,
        human_s3_path: humanS3Path,
        passport_name: selectedPassport,
        sheet_name: selectedSheet
      };
      
      // Send the message using the WebSocket API
      const messageSent = await sendWebSocketMessage(evaluateMessage);
      
      if (!messageSent) {
        throw new Error('Failed to send evaluation message through WebSocket');
      }
      
      toast({
        title: 'Evaluation Started',
        description: 'Passport evaluation has begun. Watch for real-time updates.',
        status: 'info',
        duration: 3000,
        isClosable: true,
      });
      
    } catch (error) {
      console.error('Error evaluating passport:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error occurred';
      toast({
        title: 'Error',
        description: 'Failed to evaluate passport: ' + errorMessage,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
      setIsStreaming(false);
      setIsLoading(false);
    }
  };

  const renderUploadProcessTab = () => {
    return (
      <Box
        borderWidth="1px"
        borderColor="gray.200"
        borderRadius="md"
        p={6}
        bg="white"
        boxShadow="sm"
        mb={8}
      >
        <Heading size="md" mb={6}>Create Passport from Template</Heading>

        <Box mb={6}>
          <FormControl mb={4}>
            <FormLabel>Account Number:</FormLabel>
            <Input
              placeholder="Enter account number (e.g., 123456789012)"
              value={accountNumber}
              onChange={(e) => setAccountNumber(e.target.value)}
              mb={4}
            />
          </FormControl>

          {/* Sheet selection - always show predefined sheets */}
          {accountNumber && (
            <FormControl mb={4}>
              <Flex justify="space-between" align="center" mb={2}>
                <FormLabel mb={0}>Sheets to process:</FormLabel>
              </Flex>
              <Text fontSize="sm" color="gray.600" mt={2}>
                All 9 sheets will be processed in parallel: Account Info, Pre-Migration Checks, Tenable, ta, ssm, cs, conformance, eol, d4c
              </Text>
            </FormControl>
          )}

          <Text mb={2}>Select model:</Text>
          <Select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            mb={4}
            isDisabled={isLoading}
          >
            {BEDROCK_MODELS.map((model, index) => (
              <option key={index} value={model}>{MODEL_NAMES[model]}</option>
            ))}
          </Select>

          <Button
            colorScheme="blue"
            onClick={handleCreatePassport}
            isLoading={isLoading}
            loadingText="Processing"
            width="full"
            isDisabled={!accountNumber.trim()}
          >
            Create Passport
          </Button>
        </Box>

        {/* Step Function Status Display */}
        {stepFunctionStatus.isRunning && (
          <Box
            mt={4}
            p={4}
            borderWidth="1px"
            borderColor="blue.200"
            borderRadius="md"
            bg="blue.50"
          >
            <Flex align="center" justify="space-between" mb={3}>
              <Text fontSize="sm" fontWeight="bold" color="blue.700">
                <Icon as={InfoIcon} mr={2} boxSize={3} /> Step Function Progress
              </Text>
              <Text fontSize="xs" color="gray.500">
                {stepFunctionStatus.completedSteps.length} / {stepFunctionStatus.totalSteps} completed
              </Text>
            </Flex>
            
            <Progress 
              value={(stepFunctionStatus.completedSteps.length / stepFunctionStatus.totalSteps) * 100} 
              colorScheme="blue" 
              mb={3}
              size="sm"
            />
            
            <Text fontSize="sm" color="blue.600" mb={2}>
              Current: {stepFunctionStatus.currentStep}
            </Text>
            
            {stepFunctionStatus.completedSteps.length > 0 && (
              <Box>
                <Text fontSize="xs" color="gray.600" mb={1}>Completed steps:</Text>
                <VStack spacing={1} align="stretch">
                  {stepFunctionStatus.completedSteps.map((step, index) => (
                    <Flex key={index} align="center">
                      <Icon as={CheckCircleIcon} color="green.500" boxSize={3} mr={2} />
                      <Text fontSize="xs" color="gray.700">{step}</Text>
                    </Flex>
                  ))}
                </VStack>
              </Box>
            )}
          </Box>
        )}

        {/* Success Status Display */}
        {!stepFunctionStatus.isRunning && !isLoading && stepFunctionStatus.executionArn && stepFunctionStatus.currentStep === "Completed" && (
          <Box
            mt={4}
            p={4}
            borderWidth="1px"
            borderColor="green.200"
            borderRadius="md"
            bg="green.50"
          >
            <Flex align="center">
              <Icon as={CheckCircleIcon} color="green.500" boxSize={5} mr={3} />
              <Text fontSize="md" fontWeight="bold" color="green.700">
                Passport creation Succeeded for Account {stepFunctionStatus.accountNumber}
              </Text>
            </Flex>
          </Box>
        )}

        {/* Failed Status Display */}
        {!stepFunctionStatus.isRunning && !isLoading && stepFunctionStatus.executionArn && stepFunctionStatus.currentStep?.includes("Failed") && (
          <Box
            mt={4}
            p={4}
            borderWidth="1px"
            borderColor="red.200"
            borderRadius="md"
            bg="red.50"
          >
            <Flex align="center">
              <Icon as={WarningIcon} color="red.500" boxSize={5} mr={3} />
              <Text fontSize="md" fontWeight="bold" color="red.700">
                Passport creation Failed for Account {stepFunctionStatus.accountNumber}
              </Text>
            </Flex>
          </Box>
        )}

        {/* Processing Status */}
        {isLoading && !stepFunctionStatus.isRunning && (
          <Box
            mt={4}
            p={3}
            borderWidth="1px"
            borderColor="blue.200"
            borderRadius="md"
            bg="blue.50"
          >
            <Flex align="center">
              <Icon as={TimeIcon} mr={2} boxSize={4} color="blue.500" />
              <Text fontSize="sm" color="blue.700">Processing...</Text>
            </Flex>
          </Box>
        )}
      </Box>
    );
  };

  const renderEvaluationResults = () => {
    if (!evaluationResult) return null;
    
    const { similarity_score, explanation } = evaluationResult;
    const getScoreColor = (score: number) => {
      if (score > 80) return 'green';
      if (score < 50) return 'red';
      return 'yellow';
    };
    
    const scoreColor = getScoreColor(similarity_score);
    
    return (
      <Box
        borderWidth="1px"
        borderColor={`${scoreColor}.200`}
        borderRadius="md"
        p={6}
        bg={`${scoreColor}.50`}
        boxShadow="sm"
        mb={6}
      >
        <Heading size="md" mb={4} color={`${scoreColor}.700`}>Evaluation Results</Heading>
        
        <Progress 
          value={similarity_score} 
          colorScheme={scoreColor} 
          size="lg" 
          mb={4}
          borderRadius="md"
        />
        
        <Text 
          fontSize="4xl" 
          fontWeight="bold" 
          color={`${scoreColor}.700`}
          textAlign="center"
          mb={4}
        >
          {similarity_score}%
        </Text>
        
        <Heading size="sm" mb={3} color={`${scoreColor}.700`}>Evaluation</Heading>
        <Text color={`${scoreColor}.800`} lineHeight="1.6">
          {explanation}
        </Text>
      </Box>
    );
  };

  // New function to render the Evaluate tab
  const renderEvaluateTab = () => {
    return (
      <VStack spacing={6} align="stretch">
        {renderEvaluationResults()}
        <Box
          borderWidth="1px"
          borderColor="gray.200"
          borderRadius="md"
          p={6}
          bg="white"
          boxShadow="sm"
        >
        <Heading size="md" mb={6}>View Generated Passports</Heading>

        <Box mb={6}>
          <FormControl mb={4}>
            <FormLabel>Select a completed passport:</FormLabel>
            <Flex justify="space-between" align="center" mb={2}>
              <Text fontSize="sm" color="blue.600">
                {selectedPassport ? `Viewing: ${selectedPassport}` : "Select a passport to view"}
              </Text>
              <Button 
                size="sm" 
                onClick={fetchCompletedPassports} 
                leftIcon={<Icon as={TimeIcon} />}
              >
                Refresh Files
              </Button>
            </Flex>
            <Select
              placeholder="Select passport"
              value={selectedPassport}
              onChange={(e) => setSelectedPassport(e.target.value)}
              mb={4}
            >
              {completedPassports.map((file, index) => (
                <option key={index} value={file}>{file}</option>
              ))}
            </Select>
          </FormControl>
          
          {/* Sheet selection dropdown */}
          {selectedPassport && sheetNames.length > 0 && (
            <FormControl mb={4}>
              <FormLabel>Select a sheet:</FormLabel>
              <Select
                value={selectedSheet}
                onChange={(e) => setSelectedSheet(e.target.value)}
                mb={4}
              >
                {sheetNames.map((sheet, index) => (
                  <option key={index} value={sheet}>{sheet}</option>
                ))}
              </Select>
            </FormControl>
          )}

          <Flex gap={4}>
            <Button
              colorScheme="blue"
              onClick={handleViewPassport}
              width="full"
              isLoading={isLoading}
            >
              Load Passport
            </Button>
            
            {selectedPassport && selectedSheet && (
              <Button
                colorScheme="green"
                onClick={viewSheetData}
                width="full"
              >
                View Sheet Data
              </Button>
            )}
          </Flex>
          
          {/* Large Evaluate Passport Button */}
          {selectedPassport && selectedSheet && (
            <Button
              mt={6}
              size="lg"
              height="16"
              colorScheme="teal"
              leftIcon={<Icon as={CheckCircleIcon} boxSize={6} />}
              onClick={handleEvaluatePassport}
              width="full"
              fontSize="lg"
              fontWeight="bold"
              isLoading={isLoading}
              loadingText="Evaluating"
            >
              Evaluate Passport
            </Button>
          )}
        </Box>
        
        {/* Display Sheet Data Tables */}
        {(sheetData.length > 0 || humanSheetData.length > 0) && (
          <Box
            borderWidth="1px"
            borderColor="gray.200"
            borderRadius="md"
            p={6}
            bg="white"
            boxShadow="sm"
          >
            <Heading size="md" mb={4}>Sheet Data: {selectedSheet}</Heading>
            
            <SimpleGrid columns={2} spacing={4}>
              {sheetData.length > 0 && (
                <Box bg="blue.50" p={4} borderRadius="md" borderWidth="1px" borderColor="blue.200">
                  <Heading size="sm" mb={3} color="blue.700">AI Generated Data</Heading>
                  <TableContainer>
                    <Table variant="simple" size="sm">
                      <Thead>
                        <Tr>
                          {Object.keys(sheetData[0] || {}).map((key, index) => (
                            <Th key={index}>{key}</Th>
                          ))}
                        </Tr>
                      </Thead>
                      <Tbody>
                        {sheetData.slice(0, 10).map((row, index) => (
                          <Tr key={index}>
                            {Object.values(row).map((value: any, cellIndex) => (
                              <Td key={cellIndex}>{String(value || '')}</Td>
                            ))}
                          </Tr>
                        ))}
                      </Tbody>
                    </Table>
                  </TableContainer>
                  {sheetData.length > 10 && (
                    <Text fontSize="sm" color="blue.600" mt={2}>
                      Showing first 10 of {sheetData.length} rows
                    </Text>
                  )}
                </Box>
              )}
              
              {humanSheetData.length > 0 && (
                <Box bg="green.50" p={4} borderRadius="md" borderWidth="1px" borderColor="green.200">
                  <Heading size="sm" mb={3} color="green.700">Human Generated Data</Heading>
                  <TableContainer>
                    <Table variant="simple" size="sm">
                      <Thead>
                        <Tr>
                          {Object.keys(humanSheetData[0] || {}).map((key, index) => (
                            <Th key={index}>{key}</Th>
                          ))}
                        </Tr>
                      </Thead>
                      <Tbody>
                        {humanSheetData.slice(0, 10).map((row, index) => (
                          <Tr key={index}>
                            {Object.values(row).map((value: any, cellIndex) => (
                              <Td key={cellIndex}>{String(value || '')}</Td>
                            ))}
                          </Tr>
                        ))}
                      </Tbody>
                    </Table>
                  </TableContainer>
                  {humanSheetData.length > 10 && (
                    <Text fontSize="sm" color="green.600" mt={2}>
                      Showing first 10 of {humanSheetData.length} rows
                    </Text>
                  )}
                </Box>
              )}
            </SimpleGrid>
          </Box>
        )}
        </Box>
      </VStack>
    );
  };

  return (
    <Container maxW="container.xl" p={0}>
      <Box py={5} bg="white">
        <Flex justify="space-between" align="center" mb={6}>
          <Heading size="lg">AWS Infrastructure Optimization</Heading>
        </Flex>

        {/* Navigation Tabs */}
        <Flex borderBottomWidth="1px" borderColor="gray.200" mb={8}>
          <HStack spacing={0}>
            <Box
              px={6}
              py={2}
              cursor="pointer"
              borderBottomWidth={activeTab === 'dashboard' ? "3px" : "0px"}
              borderBottomColor={activeTab === 'dashboard' ? "blue.500" : "transparent"}
              fontWeight="medium"
              color={activeTab === 'dashboard' ? "blue.600" : "gray.700"}
              _hover={{ bg: activeTab !== 'dashboard' ? 'gray.50' : undefined }}
              onClick={() => setActiveTab('dashboard')}
            >
              <Flex align="center">
                <Icon as={EditIcon} mr={2} />
                <Text>Dashboard</Text>
              </Flex>
            </Box>
            <Box
              px={6}
              py={2}
              cursor="pointer"
              borderBottomWidth={activeTab === 'evaluate' ? "3px" : "0px"}
              borderBottomColor={activeTab === 'evaluate' ? "blue.500" : "transparent"}
              fontWeight="medium"
              color={activeTab === 'evaluate' ? "blue.600" : "gray.700"}
              _hover={{ bg: activeTab !== 'evaluate' ? 'gray.50' : undefined }}
              onClick={() => setActiveTab('evaluate')}
            >
              <Flex align="center">
                <Icon as={CheckCircleIcon} mr={2} />
                <Text>View Results</Text>
              </Flex>
            </Box>
          </HStack>
        </Flex>

        {/* Tab Content */}
        {activeTab === 'evaluate' && renderEvaluateTab()}
        {activeTab === 'dashboard' && (
          <>
            {/* Stat Cards */}
            <SimpleGrid columns={{ base: 1, sm: 2, md: 3, lg: 5 }} spacing={4} mb={8}>
              <StatCard
                title="Total AWS Accounts"
                value="180"
                icon={InfoIcon}
                color="blue.500"
              />
              <StatCard
                title="Completed"
                value="48"
                icon={CheckCircleIcon}
                color="green.500"
              />
              <StatCard
                title="In Progress"
                value="32"
                icon={TimeIcon}
                color="blue.500"
              />
              <StatCard
                title="Auto-Approved"
                value="28"
                icon={CheckIcon}
                color="green.500"
              />
              <StatCard
                title="Needs Review"
                value="20"
                icon={WarningIcon}
                color="orange.500"
              />
            </SimpleGrid>

            {/* Progress Bars Section */}
            <Box
              borderWidth="1px"
              borderColor="gray.200"
              borderRadius="md"
              p={6}
              bg="white"
              boxShadow="sm"
              mb={8}
            >
              <Heading size="md" mb={6}>Migration Progress</Heading>

              <Box mb={6}>
                <Flex justify="space-between" mb={1}>
                  <Text fontWeight="medium">Overall Progress</Text>
                  <Text fontWeight="medium">26.7% Complete</Text>
                </Flex>
                <Progress
                  value={26.7}
                  size="md"
                  colorScheme="blue"
                  borderRadius="md"
                  bg="gray.100"
                />
              </Box>

              <SimpleGrid columns={3} spacing={10} mt={8}>
                <VStack>
                  <Text fontSize="3xl" fontWeight="bold" color="green.500">48</Text>
                  <Text color="gray.600">Migrated</Text>
                </VStack>
                <VStack>
                  <Text fontSize="3xl" fontWeight="bold" color="blue.500">32</Text>
                  <Text color="gray.600">In Progress</Text>
                </VStack>
                <VStack>
                  <Text fontSize="3xl" fontWeight="bold">100</Text>
                  <Text color="gray.600">Pending</Text>
                </VStack>
              </SimpleGrid>
            </Box>

            {/* File Browser Section */}
            <Box mb={8}>
              <FileBrowser
                onFileSelect={(filename) => {
                  toast({
                    title: 'File Selected',
                    description: `Selected file: ${filename}`,
                    status: 'success',
                    duration: 3000,
                    isClosable: true,
                  });
                }}
              />
            </Box>
          </>
        )}

      </Box>
    </Container>
  );
};

export default Dashboard;