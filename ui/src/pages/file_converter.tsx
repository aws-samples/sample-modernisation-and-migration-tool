import React, { useState, /* useEffect, */ useRef, ChangeEvent } from 'react';
import {
  Box,
  Button,
  Container,
  FormControl,
  FormLabel,
  Heading,
  Input,
  Radio,
  RadioGroup,
  Select,
  Slider,
  SliderTrack,
  SliderFilledTrack,
  SliderThumb,
  Stack,
  Tab,
  Tabs,
  TabList,
  TabPanel,
  TabPanels,
  Text,
  Textarea,
  useToast,
  Spinner,
  Accordion,
  AccordionItem,
  AccordionButton,
  AccordionPanel,
  AccordionIcon,
  Flex,
  Grid,
  GridItem
} from '@chakra-ui/react';
import { AddIcon, MinusIcon } from '@chakra-ui/icons';
import axios from 'axios';

// Constants
const MAX_CHARS_DESCRIPTION = 5000;
const MAX_CHARS_FEW_SHOTS_INPUT = 5000;
const MAX_CHARS_FEW_SHOTS_OUTPUT = 5000;
const MAX_FEW_SHOTS = 5;

// Type definitions
interface FewShot {
  input: string;
  output: string;
}

interface LlmCodeResponse {
  code: string;
  explanation?: string;
  // Add other properties as needed
}

const FileConverter: React.FC = () => {
  // State variables
  const [codeInputType, setCodeInputType] = useState<string>('Enter file manually');
  const [inputCode, setInputCode] = useState<string>('');
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [inputLanguage, setInputLanguage] = useState<string>('');
  const [outputLanguage, setOutputLanguage] = useState<string>('');
  const [instructions, setInstructions] = useState<string>('');
  const [instructionsInputType, setInstructionsInputType] = useState<string>('Enter instructions manually');
  const [uploadedInstructions, setUploadedInstructions] = useState<File | null>(null);
  const [fewShotsInputType, setFewShotsInputType] = useState<string>('Enter few shots manually');
  const [fewShots, setFewShots] = useState<FewShot[]>([]);
  const [numFewShots, setNumFewShots] = useState<number>(0);
  const [templateInputType, setTemplateInputType] = useState<string>('Enter template manually');
  const [template, setTemplate] = useState<string>('');
  const [uploadedTemplate, setUploadedTemplate] = useState<File | null>(null);
  const [aiModel, setAiModel] = useState<string>('Bedrock: Claude Sonnet 4');
  const [temperature, setTemperature] = useState<number>(0.7);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [llmCodeResponse, setLlmCodeResponse] = useState<LlmCodeResponse | null>(null);
  const [modelsDisplayed, setModelsDisplayed] = useState<string[]>(['Bedrock: Claude Sonnet 4', 'Bedrock: Claude Sonnet 4.5', 'Bedrock: Claude Opus 4.5', 'Bedrock: Claude 3.5 Sonnet', 'Bedrock: Claude 3 Opus', 'Bedrock: Claude 3 Haiku']);

  const toast = useToast();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const templateInputRef = useRef<HTMLInputElement>(null);
  const fewShotsInputRef = useRef<HTMLInputElement>(null);
  const instructionsInputRef = useRef<HTMLInputElement>(null);

  // Handle file upload
  const handleFileUpload = (event: ChangeEvent<HTMLInputElement>): void => {
    const file = event.target.files?.[0];
    if (file) {
      setUploadedFile(file);
      const reader = new FileReader();
      reader.onload = (e: ProgressEvent<FileReader>) => {
        if (e.target?.result) {
          setInputCode(e.target.result as string);
        }
      };
      reader.readAsText(file);
    }
  };

  // Handle template upload
  const handleTemplateUpload = (event: ChangeEvent<HTMLInputElement>): void => {
    const file = event.target.files?.[0];
    if (file) {
      setUploadedTemplate(file);
      const reader = new FileReader();
      reader.onload = (e: ProgressEvent<FileReader>) => {
        if (e.target?.result) {
          setTemplate(e.target.result as string);
        }
      };
      reader.readAsText(file);
    }
  };

  // Handle instructions upload
  const handleInstructionsUpload = (event: ChangeEvent<HTMLInputElement>): void => {
    const file = event.target.files?.[0];
    if (file) {
      setUploadedInstructions(file);
      const reader = new FileReader();
      reader.onload = (e: ProgressEvent<FileReader>) => {
        if (e.target?.result) {
          setInstructions(e.target.result as string);
        }
      };
      reader.readAsText(file);
    }
  };

  // Handle few shots upload
  const handleFewShotsUpload = (event: ChangeEvent<HTMLInputElement>): void => {
    const file = event.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e: ProgressEvent<FileReader>) => {
        try {
          if (e.target?.result) {
            const parsedFewShots = JSON.parse(e.target.result as string) as FewShot[];
            setFewShots(parsedFewShots);
            setNumFewShots(parsedFewShots.length);
          }
        } catch (error) {
          toast({
            title: 'Error parsing JSON',
            description: 'Please ensure your file contains valid JSON',
            status: 'error',
            duration: 5000,
            isClosable: true,
          });
        }
      };
      reader.readAsText(file);
    }
  };

  // Update few shots
  const updateFewShot = (index: number, field: 'input' | 'output', value: string) => {
    const updatedFewShots = [...fewShots];
    if (!updatedFewShots[index]) {
      updatedFewShots[index] = { input: '', output: '' };
    }
    updatedFewShots[index][field] = value;
    setFewShots(updatedFewShots);
  };

  // Generate code
  const generateCode = async () => {
    if (!inputCode) {
      toast({
        title: 'No code provided',
        description: 'Please enter or upload code to translate',
        status: 'warning',
        duration: 5000,
        isClosable: true,
      });
      return;
    }

    setIsLoading(true);

    try {
      const { connectWebSocket, sendWebSocketMessage, registerMessageHandler } = await import('../api/websocket');
      
      // Connect to WebSocket
      const sessionId = `session_${Date.now()}`;
      await connectWebSocket(sessionId);
      
      // Register message handler for response
      registerMessageHandler('message', (data: any) => {
        console.log('WebSocket message received:', data);
        
        if (data.error || data.errorMessage) {
          const errorMsg = data.error || data.errorMessage || 'Lambda function returned an error';
          toast({
            title: 'Lambda Error',
            description: errorMsg,
            status: 'error',
            duration: 8000,
            isClosable: true,
          });
          setIsLoading(false);
          return;
        }
        
        if (data.llm_response || data.llm_code_response) {
          setLlmCodeResponse({ code: data.llm_response || data.llm_code_response });
        }
        
        if (data.action === 'close') {
          setIsLoading(false);
        }
      });
      
      // Send message to generate route
      const message = {
        action: 'generate',
        route: 'generate',
        input_code: inputCode,
        input_coding_language: inputLanguage,
        output_coding_language: outputLanguage,
        instructions: instructions || '',
        few_shot_examples: fewShots.length > 0 ? JSON.stringify(fewShots) : '',
        template: template || '',
        model_params: {
          model_id: aiModel.includes('Claude Sonnet 4.5') ? 'global.anthropic.claude-sonnet-4-5-20250929-v1:0' :
                   aiModel.includes('Claude Opus 4.5') ? 'global.anthropic.claude-opus-4-5-20251101-v1:0' :
                   aiModel.includes('Claude Sonnet 4') ? 'us.anthropic.claude-sonnet-4-20250514-v1:0' :
                   aiModel.includes('Claude 3.5 Sonnet') ? 'anthropic.claude-3-5-sonnet-20241022-v2:0' : 
                   aiModel.includes('Claude 3 Opus') ? 'anthropic.claude-3-opus-20240229-v1:0' :
                   'anthropic.claude-3-haiku-20240307-v1:0',
          temperature: temperature,
          output_length: 4000
        }
      };
      
      await sendWebSocketMessage(message);
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'An error occurred during code generation';
      toast({
        title: 'Error generating code',
        description: errorMessage,
        status: 'error',
        duration: 5000,
        isClosable: true,
      });
      setIsLoading(false);
    }
  };

  // Render few shots fields
  const renderFewShotsFields = () => {
    return Array.from({ length: numFewShots }).map((_, idx) => (
      <Grid templateColumns="repeat(2, 1fr)" gap={4} key={idx} mt={4}>
        <GridItem>
          <FormLabel visibility={idx === 0 ? 'visible' : 'hidden'}>Input:</FormLabel>
          <Textarea
            placeholder="Exemplar Input"
            value={fewShots[idx]?.input || ''}
            onChange={(e) => updateFewShot(idx, 'input', e.target.value)}
            height="120px"
            maxLength={MAX_CHARS_FEW_SHOTS_INPUT}
          />
        </GridItem>
        <GridItem>
          <FormLabel visibility={idx === 0 ? 'visible' : 'hidden'}>Output:</FormLabel>
          <Textarea
            placeholder={`{
    "Attribute_1": "The correct value of Attribute_1",
    "Attribute_2": "The correct value of Attribute_2",
}`}
            value={fewShots[idx]?.output || ''}
            onChange={(e) => updateFewShot(idx, 'output', e.target.value)}
            height="120px"
            maxLength={MAX_CHARS_FEW_SHOTS_OUTPUT}
          />
        </GridItem>
      </Grid>
    ));
  };

  return (
    <Container maxW="container.xl" py={5}>
      <Heading as="h1" size="xl" mb={6}>File Converter</Heading>

      {/* Sidebar */}
      <Box position="fixed" top="100px" right="20px" width="250px" p={4} borderWidth="1px" borderRadius="lg" bg="white" boxShadow="sm">
        <Heading as="h3" size="md" mb={4}>Parameters</Heading>

        <FormControl mb={4}>
          <FormLabel>Language model:</FormLabel>
          <Select
            value={aiModel}
            onChange={(e) => setAiModel(e.target.value)}
          >
            {modelsDisplayed.map((model) => (
              <option key={model} value={model}>{model}</option>
            ))}
          </Select>
        </FormControl>

        <FormControl mb={4}>
          <FormLabel>Temperature: {temperature}</FormLabel>
          <Slider
            value={temperature}
            min={0}
            max={1}
            step={0.1}
            onChange={(val) => setTemperature(val)}
          >
            <SliderTrack>
              <SliderFilledTrack />
            </SliderTrack>
            <SliderThumb />
          </Slider>
        </FormControl>

        <Accordion allowToggle>
          <AccordionItem>
            <h2>
              <AccordionButton>
                <Box flex="1" textAlign="left">
                  Read more
                </Box>
                <AccordionIcon />
              </AccordionButton>
            </h2>
            <AccordionPanel pb={4}>
              to add
            </AccordionPanel>
          </AccordionItem>
        </Accordion>
      </Box>

      {/* Main Content */}
      <Box pr="280px">
        <Tabs variant="enclosed">
          <TabList>
            <Tab>📜 1. Convert File</Tab>
            <Tab>➕ 2. Instructions (optional)</Tab>
            <Tab>📚 3. Examples (optional)</Tab>
            <Tab>📄 4. Template (optional)</Tab>
          </TabList>

          <TabPanels>
            {/* Tab 1: Convert File */}
            <TabPanel>
              <RadioGroup onChange={setCodeInputType} value={codeInputType} mb={4}>
                <Stack direction="row">
                  <Radio value="Upload file">Upload file</Radio>
                  <Radio value="Enter file manually">Enter file manually</Radio>
                </Stack>
              </RadioGroup>

              {codeInputType === 'Upload file' && (
                <Box mb={4}>
                  <Text mb={2}>Note: the code or workflow must be syntactically correct in the input file</Text>
                  <Input
                    type="file"
                    ref={fileInputRef}
                    onChange={handleFileUpload}
                    display="none"
                  />
                  <Button onClick={() => fileInputRef.current?.click()}>
                    Upload your file input
                  </Button>
                  {uploadedFile && <Text mt={2}>Uploaded: {uploadedFile.name}</Text>}
                </Box>
              )}

              <Accordion defaultIndex={[0]} allowToggle mb={4}>
                <AccordionItem>
                  <h2>
                    <AccordionButton>
                      <Box flex="1" textAlign="left">
                        💻 Paste your file here
                      </Box>
                      <AccordionIcon />
                    </AccordionButton>
                  </h2>
                  <AccordionPanel pb={4}>
                    <Textarea
                      value={inputCode}
                      onChange={(e) => setInputCode(e.target.value)}
                      height="500px"
                      placeholder="Enter your code here"
                    />
                  </AccordionPanel>
                </AccordionItem>
              </Accordion>

              <Grid templateColumns="repeat(2, 1fr)" gap={4} mb={4}>
                <GridItem>
                  <FormControl>
                    <FormLabel>Input language/ file type:</FormLabel>
                    <Input
                      placeholder="e.g. Java"
                      value={inputLanguage}
                      onChange={(e) => setInputLanguage(e.target.value)}
                    />
                  </FormControl>
                </GridItem>
                <GridItem>
                  <FormControl>
                    <FormLabel>Output language/ file type:</FormLabel>
                    <Input
                      placeholder="e.g. Python"
                      value={outputLanguage}
                      onChange={(e) => setOutputLanguage(e.target.value)}
                    />
                  </FormControl>
                </GridItem>
              </Grid>

              {inputCode && (
                <Button
                  leftIcon={isLoading ? <Spinner size="sm" /> : undefined}
                  onClick={generateCode}
                  isLoading={isLoading}
                  colorScheme="blue"
                  mb={4}
                >
                  ✍️ Generate Code
                </Button>
              )}

              {(llmCodeResponse || isLoading) && (
                <Accordion defaultIndex={[0]} allowToggle>
                  <AccordionItem>
                    <h2>
                      <AccordionButton>
                        <Box flex="1" textAlign="left">
                          ✏️ Code response by the LLM
                        </Box>
                        <AccordionIcon />
                      </AccordionButton>
                    </h2>
                    <AccordionPanel pb={4}>
                      {isLoading ? (
                        <Flex justify="center" align="center" height="200px">
                          <Spinner size="xl" />
                          <Text ml={4}>Translating...</Text>
                        </Flex>
                      ) : llmCodeResponse ? (
                        <Box
                          as="pre"
                          p={4}
                          borderWidth="1px"
                          borderRadius="md"
                          bg="gray.50"
                          overflowX="auto"
                        >
                          <code>{llmCodeResponse.code}</code>
                        </Box>
                      ) : (
                        <Text>Please generate code to populate this section.</Text>
                      )}
                    </AccordionPanel>
                  </AccordionItem>
                </Accordion>
              )}
            </TabPanel>

            {/* Tab 2: Instructions */}
            <TabPanel>
              <RadioGroup onChange={setInstructionsInputType} value={instructionsInputType} mb={4}>
                <Stack direction="row">
                  <Radio value="Upload instructions">Upload instructions</Radio>
                  <Radio value="Enter instructions manually">Enter instructions manually</Radio>
                </Stack>
              </RadioGroup>

              {instructionsInputType === 'Upload instructions' && (
                <Box mb={4}>
                  <Text mb={2}>Upload a text file containing your instructions</Text>
                  <Input
                    type="file"
                    ref={instructionsInputRef}
                    onChange={handleInstructionsUpload}
                    accept=".txt,.md"
                    display="none"
                  />
                  <Button onClick={() => instructionsInputRef.current?.click()}>
                    Upload instructions file
                  </Button>
                  {uploadedInstructions && <Text mt={2}>Uploaded: {uploadedInstructions.name}</Text>}
                </Box>
              )}

              <FormControl>
                <FormLabel>You can provide optional code-level instructions such as formatting descriptions and code definitions.</FormLabel>
                <Textarea
                  placeholder="Please enter the instructions"
                  value={instructions}
                  onChange={(e) => setInstructions(e.target.value)}
                  height="150px"
                  maxLength={MAX_CHARS_DESCRIPTION}
                />
              </FormControl>
            </TabPanel>

            {/* Tab 3: Examples */}
            <TabPanel>
              <RadioGroup onChange={setFewShotsInputType} value={fewShotsInputType} mb={4}>
                <Stack direction="row">
                  <Radio value="Upload few shots">Upload few shots</Radio>
                  <Radio value="Enter few shots manually">Enter few shots manually</Radio>
                </Stack>
              </RadioGroup>

              {fewShotsInputType === 'Upload few shots' ? (
                <Box mb={4}>
                  <Text mb={2}>
                    Note: examples must be formatted as JSON list and contain two fields: <strong>input</strong> and <strong>output</strong>.
                    <br />
                    <strong>output</strong> must be a dictionary with the same key as the attributes you want to extract.
                  </Text>
                  <Input
                    type="file"
                    ref={fewShotsInputRef}
                    onChange={handleFewShotsUpload}
                    accept=".json"
                    display="none"
                  />
                  <Button onClick={() => fewShotsInputRef.current?.click()}>
                    Upload your examples
                  </Button>
                  {fewShots.length > 0 && (
                    <Text mt={2}>Uploaded: {fewShots.length} examples</Text>
                  )}
                  {fewShots.map((shot, idx) => (
                    <Grid templateColumns="repeat(2, 1fr)" gap={4} key={idx} mt={4}>
                      <GridItem>
                        <FormLabel visibility={idx === 0 ? 'visible' : 'hidden'}>Input:</FormLabel>
                        <Textarea
                          value={typeof shot.input === 'object' ? JSON.stringify(shot.input, null, 4) : shot.input}
                          isReadOnly
                          height="120px"
                        />
                      </GridItem>
                      <GridItem>
                        <FormLabel visibility={idx === 0 ? 'visible' : 'hidden'}>Output:</FormLabel>
                        <Textarea
                          value={typeof shot.output === 'object' ? JSON.stringify(shot.output, null, 4) : shot.output}
                          isReadOnly
                          height="120px"
                        />
                      </GridItem>
                    </Grid>
                  ))}
                </Box>
              ) : (
                <Box>
                  <Flex mb={4}>
                    <Button
                      leftIcon={<AddIcon />}
                      onClick={() => setNumFewShots(Math.min(MAX_FEW_SHOTS, numFewShots + 1))}
                      isDisabled={numFewShots >= MAX_FEW_SHOTS}
                      mr={2}
                    >
                      Add
                    </Button>
                    <Button
                      leftIcon={<MinusIcon />}
                      onClick={() => setNumFewShots(Math.max(0, numFewShots - 1))}
                      isDisabled={numFewShots <= 0}
                    >
                      Remove
                    </Button>
                  </Flex>
                  {renderFewShotsFields()}
                </Box>
              )}
            </TabPanel>

            {/* Tab 4: Template */}
            <TabPanel>
              <RadioGroup onChange={setTemplateInputType} value={templateInputType} mb={4}>
                <Stack direction="row">
                  <Radio value="Upload template">Upload template</Radio>
                  <Radio value="Enter template manually">Enter template manually</Radio>
                </Stack>
              </RadioGroup>

              {templateInputType === 'Upload template' && (
                <Box mb={4}>
                  <Text mb={2}>Note: the template should either have empty or constant fields</Text>
                  <Input
                    type="file"
                    ref={templateInputRef}
                    onChange={handleTemplateUpload}
                    display="none"
                  />
                  <Button onClick={() => templateInputRef.current?.click()}>
                    Upload your template
                  </Button>
                  {uploadedTemplate && <Text mt={2}>Uploaded: {uploadedTemplate.name}</Text>}
                </Box>
              )}

              <Accordion defaultIndex={[0]} allowToggle>
                <AccordionItem>
                  <h2>
                    <AccordionButton>
                      <Box flex="1" textAlign="left">
                        💻 Paste your template here
                      </Box>
                      <AccordionIcon />
                    </AccordionButton>
                  </h2>
                  <AccordionPanel pb={4}>
                    <Textarea
                      value={template}
                      onChange={(e) => setTemplate(e.target.value)}
                      height="500px"
                      placeholder="Enter your template here"
                    />
                  </AccordionPanel>
                </AccordionItem>
              </Accordion>
            </TabPanel>
          </TabPanels>
        </Tabs>
      </Box>
    </Container>
  );
};

export default FileConverter;
