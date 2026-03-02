import axios from 'axios';
import type { User, Session, Model, TokenStats } from '../types';

const api = axios.create({
  baseURL: '/api',
});

export const authService = {
  async login(username: string): Promise<User> {
    const response = await api.post<User>('/users/login', { username });
    return response.data;
  },

  async register(username: string): Promise<User> {
    const response = await api.post<User>('/users/register', { username });
    return response.data;
  },
};

export const sessionService = {
  async createSession(
    token: string,
    type: 'main' | 'project',
    projectName?: string,
    model?: string
  ): Promise<Session> {
    const response = await api.post<Session>(
      '/sessions/create',
      { type, project_name: projectName, model },
      { headers: { Authorization: `Bearer ${token}` } }
    );
    return response.data;
  },

  async listSessions(token: string): Promise<Session[]> {
    const response = await api.get<{ sessions: Session[] }>('/sessions/list', {
      headers: { Authorization: `Bearer ${token}` },
    });
    return response.data.sessions;
  },
};

export const modelService = {
  async listModels(): Promise<Model[]> {
    const response = await api.get<{ models: Model[] }>('/models/list');
    return response.data.models;
  },
};

export const chatService = {
  sendMessage(
    _token: string,
    sessionId: string,
    message: string,
    model?: string
  ): EventSource {
    const params = new URLSearchParams({
      session_id: sessionId,
      message,
      ...(model && { model }),
    });

    const eventSource = new EventSource(
      `/api/chat/send?${params.toString()}`,
      {
        withCredentials: true,
      }
    );

    return eventSource;
  },
};

export const statsService = {
  async getTokenStats(
    token: string,
    sessionId?: string,
    projectName?: string
  ): Promise<TokenStats> {
    const params = new URLSearchParams();
    if (sessionId) params.append('session_id', sessionId);
    if (projectName) params.append('project_name', projectName);

    const response = await api.get<TokenStats>(
      `/stats/tokens?${params.toString()}`,
      {
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    return response.data;
  },
};
