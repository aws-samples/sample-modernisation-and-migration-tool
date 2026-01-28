// Common type definitions for the application

export interface FewShot {
  input: string;
  output: string;
}

export interface LlmCodeResponse {
  code: string;
  explanation?: string;
  model?: string;
  timestamp?: string;
}

export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface Account {
  id: string;
  name: string;
  region?: string;
  status?: 'active' | 'inactive';
}

export interface ComplianceItem {
  id: string;
  title: string;
  description: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  status: 'compliant' | 'non-compliant' | 'unknown';
  category: string;
}

export interface RemediationItem {
  id: string;
  title: string;
  description: string;
  code: string;
  language: string;
  category: string;
  tags: string[];
}

export interface MigrationTask {
  id: string;
  name: string;
  description: string;
  status: 'pending' | 'in-progress' | 'completed' | 'failed';
  progress: number;
  estimatedTime?: number;
  actualTime?: number;
}

export interface WebSocketMessage {
  type: string;
  data: any;
  timestamp: string;
}

export interface ConfigData {
  apiUrl: string;
  wsUrl: string;
  region: string;
  s3Bucket: string;
}

// Event handler types
export type FileUploadHandler = (event: React.ChangeEvent<HTMLInputElement>) => void;
export type ButtonClickHandler = (event: React.MouseEvent<HTMLButtonElement>) => void;
export type InputChangeHandler = (event: React.ChangeEvent<HTMLInputElement>) => void;
export type TextareaChangeHandler = (event: React.ChangeEvent<HTMLTextAreaElement>) => void;
export type SelectChangeHandler = (event: React.ChangeEvent<HTMLSelectElement>) => void;
