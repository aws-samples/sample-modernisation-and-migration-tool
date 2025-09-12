import { getConfig } from '../config';

export const listS3Objects = async (prefix: string = '', accessToken: string = '') => {
  try {
    const config = await getConfig();
    const baseUrl = config.API.BASE_URL;

    // Build query parameters
    const queryParams = new URLSearchParams();
    if (prefix) {
      queryParams.append('prefix', prefix);
    }

    const url = `${baseUrl}/files${queryParams.toString() ? '?' + queryParams.toString() : ''}`;

    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };

    // Add authorization header if token is provided
    if (accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`;
    }

    const response = await fetch(url, {
      method: 'GET',
      headers
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    const data = await response.json();

    // Return the files array from the current Lambda response format
    return data.files || [];
  } catch (error) {
    console.error('Error listing S3 objects:', error);
    throw error;
  }
};
