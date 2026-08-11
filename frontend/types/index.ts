// Type definitions
export interface User {
  id: string;
  email: string;
  full_name?: string;
}

export interface Dataset {
  id: string;
  name: string;
  description?: string;
  file_format: string;
  row_count: number;
  column_count: number;
  uploaded_at: string;
}

export interface Analysis {
  id: string;
  question: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  response?: string;
  created_at: string;
}

export interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp?: string;
}
