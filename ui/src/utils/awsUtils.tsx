// This file will be used when AWS credentials are properly set up

import { S3Client, ListObjectsV2Command } from '@aws-sdk/client-s3';
import { LambdaClient, InvokeCommand } from '@aws-sdk/client-lambda';

// AWS configuration
const region = 'us-east-1';
const s3Bucket = 'informa-migration-12345';
const s3Prefix = 'GenAI data/passports_to_migrate';
const lambdaFunction = 'pass-mig-generate-passport';

/**
 * List objects in the S3 bucket
 * @returns {Promise<Array<string>>} List of filenames
 */
export const listS3Objects = async () => {
  try {
    // Configure S3 client
    const s3Client = new S3Client({
      region: region
    });

    // Create command to list objects
    const command = new ListObjectsV2Command({
      Bucket: s3Bucket,
      Prefix: s3Prefix
    });

    // Send the command
    const response = await s3Client.send(command);

    // Extract filenames from the response
    const files = (response.Contents || []).map(obj => {
      const key = obj.Key;
      // Get just the filename from the full path
      return key ? key.split('/').pop() : '';
    }).filter(Boolean); // Remove any empty strings

    return files;
  } catch (error) {
    console.error('Error listing S3 objects:', error);
    throw error;
  }
};

/**
 * Invoke Lambda function to create passport
 * @param {string} filename The filename to process
 * @returns {Promise<any>} Lambda response
 */
export const createPassport = async (filename: string) => {
  try {
    // Configure Lambda client
    const lambdaClient = new LambdaClient({
      region: region
    });

    // Create command to invoke Lambda
    const command = new InvokeCommand({
      FunctionName: lambdaFunction,
      InvocationType: 'RequestResponse',
      Payload: JSON.stringify({ filename })
    });

    // Send the command
    const response = await lambdaClient.send(command);

    // Check response
    if (response.StatusCode !== 200) {
      throw new Error(`Lambda invocation failed with status: ${response.StatusCode}`);
    }

    return response;
  } catch (error) {
    console.error('Error creating passport:', error);
    throw error;
  }
};
