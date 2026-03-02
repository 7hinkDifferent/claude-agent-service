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
}

export interface Model {
  id: string;
  name: string;
  description: string;
}
