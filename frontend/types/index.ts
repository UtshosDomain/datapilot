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
  file_name?: string;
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

// Phase 7: persisted conversation threads
export interface Conversation {
  id: string;
  user_id: string;
  dataset_id: string;
  title?: string | null;
  created_at: string;
  updated_at?: string | null;
}

export interface ConversationMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  analysis_id?: string | null;
  created_at: string;
}

export interface ConversationWithMessages extends Conversation {
  messages: ConversationMessage[];
}

export interface ConversationListResponse {
  conversations: Conversation[];
}
