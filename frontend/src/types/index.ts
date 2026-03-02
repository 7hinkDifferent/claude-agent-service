export interface User {
  user_id: string;
  username: string;
  session_token: string;
}

export interface Session {
  session_id: string;
  session_hash: string;
  type: 'main' | 'project';
  working_dir: string;
  model: string;
  created_at: string;
}

export interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  blocks?: MessageBlock[];
  usage?: TokenUsage;
}

export interface MessageBlock {
  type: 'text' | 'tool_use' | 'tool_result' | 'thinking';
  content?: string;
  tool?: string;
  input?: unknown;
  output?: string;
}

export interface TokenUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface TokenStats {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
  by_model?: Record<string, TokenUsage>;
}

export interface Model {
  id: string;
  name: string;
  description: string;
}
