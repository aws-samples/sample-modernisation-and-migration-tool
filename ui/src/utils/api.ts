import axios from 'axios';
import { fetchAuthSession } from 'aws-amplify/auth';
import { getConfig } from '../config';

// Create an axios instance with common configuration
let api: any = null;

/**
 * Get the ID token (contains user identity information)
 */
export async function getIdToken(): Promise<string | undefined> {
  try {
    const session = await fetchAuthSession();
    return session.tokens?.idToken?.toString();
  } catch (error) {
    console.error('Failed to get ID token:', error);
    return undefined;
  }
}

/**
 * Get user information from the ID token payload
 */
export async function getUserInfo(): Promise<any> {
  try {
    const session = await fetchAuthSession();
    const idToken = session.tokens?.idToken;
    return idToken?.payload || null;
  } catch (error) {
    console.error('Failed to get user info:', error);
    return null;
  }
}

/**
 * Check if user is currently authenticated
 */
export async function isAuthenticated(): Promise<boolean> {
  try {
    const session = await fetchAuthSession();
    return !!(session.tokens?.accessToken);
  } catch (error) {
    console.error('Failed to check authentication status:', error);
    return false;
  }
}

/**
 * Initialize the API client with the correct base URL and authentication
 */
async function initializeApi() {
  if (api) {
    return api;
  }

  const config = await getConfig();

  api = axios.create({
    baseURL: config.API.BASE_URL,
    timeout: 30000,
    headers: {
      'Content-Type': 'application/json'
    }
  });

  // Add request interceptor for authentication
  api.interceptors.request.use(
    async (config: any) => {
      try {
        // Get ID token from Amplify (this is what the JWT authorizer expects)
        const idToken = await getIdToken();
        if (idToken) {
          config.headers.Authorization = `Bearer ${idToken}`;
        }
      } catch (error) {
        console.error('Failed to add auth token to request:', error);
      }
      return config;
    },
    (error: any) => {
      return Promise.reject(error);
    }
  );

  // Add response interceptor for error handling
  api.interceptors.response.use(
    (response: any) => response,
    (error: any) => {
      if (error.response?.status === 401) {
        console.error('Authentication failed - user may need to sign in again');
        // Could trigger a re-authentication flow here
      }
      return Promise.reject(error);
    }
  );

  return api;
}

/**
 * Get the initialized API client
 */
async function getApiClient() {
  return await initializeApi();
}

// API Functions
export const generateDiscoveryReport = async (accounts: any[], dataSources: any[]) => {
  try {
    const apiClient = await getApiClient();
    const response = await apiClient.post('/discovery-report', {
      accounts,
      dataSources
    });
    return response.data;
  } catch (error) {
    console.error('Error generating discovery report:', error);
    throw error;
  }
};

export const getRemediationRecommendations = async (accountId: string, issues: any[]) => {
  try {
    const apiClient = await getApiClient();
    const response = await apiClient.post('/remediation-recommendations', {
      accountId,
      issues
    });
    return response.data;
  } catch (error) {
    console.error('Error getting remediation recommendations:', error);
    throw error;
  }
};

export const generateTerraformCode = async (accountId: string, resource: any, controlRule: any) => {
  try {
    const apiClient = await getApiClient();
    const response = await apiClient.post('/generate-terraform', {
      accountId,
      resource,
      controlRule
    });
    return response.data.terraformCode;
  } catch (error) {
    console.error('Error generating Terraform code:', error);
    throw error;
  }
};

// File management API functions
export const listFiles = async (prefix: string = '') => {
  try {
    const apiClient = await getApiClient();

    // Build query parameters if prefix is provided
    const queryParams = prefix ? `?prefix=${encodeURIComponent(prefix)}` : '';
    const response = await apiClient.get(`/files${queryParams}`);

    return response.data;
  } catch (error) {
    console.error('Error listing files:', error);
    throw error;
  }
};

export const getPresignedUrl = async (filePath: string) => {
  try {
    const apiClient = await getApiClient();
    const response = await apiClient.get(`/presigned-url?path=${encodeURIComponent(filePath)}`);
    return response.data.url; // The API should return { url: "presigned-url-here" }
  } catch (error) {
    console.error('Error getting presigned URL:', error);
    throw error;
  }
};

export const downloadFileWithPresignedUrl = async (presignedUrl: string) => {
  try {
    // Use fetch API to download the file directly with the presigned URL
    const response = await fetch(presignedUrl, {
      mode: 'cors',
      credentials: 'omit'
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const arrayBuffer = await response.arrayBuffer();
    return arrayBuffer;
  } catch (error) {
    console.error('Error downloading file with presigned URL:', error);
    throw error;
  }
};

const apiExports = {
  getApiClient,
  generateDiscoveryReport,
  getRemediationRecommendations,
  generateTerraformCode,
  listFiles,
  getPresignedUrl,
  downloadFileWithPresignedUrl,
  getIdToken,
  getUserInfo,
  isAuthenticated
};

export { getApiClient };
export default apiExports;
