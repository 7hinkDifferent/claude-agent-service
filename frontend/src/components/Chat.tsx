import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import Prism from 'prismjs';
import 'prismjs/themes/prism.css';
import { sessionService, modelService, chatService, statsService } from '../services/api';
import type { User, Session, Message, Model, MessageBlock, TokenUsage, TokenStats } from '../types';

interface ChatProps {
  user: User;
  onLogout: () => void;
}

function MessageBlockDisplay({ block }: { block: MessageBlock }) {
  const [collapsed, setCollapsed] = useState(true);

  if (block.type === 'text') {
    return <ReactMarkdown>{block.content || ''}</ReactMarkdown>;
  }

  if (block.type === 'thinking') {
    return (
      <div style={{ padding: '10px', backgroundColor: '#fff3cd', borderLeft: '3px solid #ffc107', marginBottom: '10px' }}>
        <div
          onClick={() => setCollapsed(!collapsed)}
          style={{ cursor: 'pointer', fontWeight: 'bold', fontSize: '12px', marginBottom: '5px' }}
        >
          💭 Thinking {collapsed ? '▶' : '▼'}
        </div>
        {!collapsed && <div style={{ fontSize: '12px', whiteSpace: 'pre-wrap' }}>{block.content}</div>}
      </div>
    );
  }

  if (block.type === 'tool_use') {
    return (
      <div style={{ padding: '10px', backgroundColor: '#e3f2fd', borderLeft: '3px solid #2196F3', marginBottom: '10px' }}>
        <div
          onClick={() => setCollapsed(!collapsed)}
          style={{ cursor: 'pointer', fontWeight: 'bold', fontSize: '12px', marginBottom: '5px' }}
        >
          🔧 Tool: {block.tool} {collapsed ? '▶' : '▼'}
        </div>
        {!collapsed && (
          <pre style={{ fontSize: '11px', overflow: 'auto', backgroundColor: '#f5f5f5', padding: '5px' }}>
            {JSON.stringify(block.input, null, 2)}
          </pre>
        )}
      </div>
    );
  }

  if (block.type === 'tool_result') {
    return (
      <div style={{ padding: '10px', backgroundColor: '#f3e5f5', borderLeft: '3px solid #9c27b0', marginBottom: '10px' }}>
        <div
          onClick={() => setCollapsed(!collapsed)}
          style={{ cursor: 'pointer', fontWeight: 'bold', fontSize: '12px', marginBottom: '5px' }}
        >
          ✅ Result: {block.tool} {collapsed ? '▶' : '▼'}
        </div>
        {!collapsed && (
          <pre style={{ fontSize: '11px', overflow: 'auto', backgroundColor: '#f5f5f5', padding: '5px' }}>
            <code>{block.output}</code>
          </pre>
        )}
      </div>
    );
  }

  return null;
}

export default function Chat({ user, onLogout }: ChatProps) {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [currentSession, setCurrentSession] = useState<Session | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [models, setModels] = useState<Model[]>([]);
  const [selectedModel, setSelectedModel] = useState('claude-opus-4-6');
  const [showProjectDialog, setShowProjectDialog] = useState(false);
  const [projectName, setProjectName] = useState('');
  const [sessionStats, setSessionStats] = useState<TokenStats | null>(null);
  const [showStatsPage, setShowStatsPage] = useState(false);
  const [userStats, setUserStats] = useState<TokenStats | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadModels();
    loadSessions();
  }, []);

  useEffect(() => {
    if (currentSession) {
      loadSessionStats(currentSession.session_id);
    }
  }, [currentSession]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    Prism.highlightAll();
  }, [messages]);

  const loadModels = async () => {
    try {
      const modelList = await modelService.listModels();
      setModels(modelList);
    } catch (err) {
      console.error('Failed to load models:', err);
    }
  };

  const loadSessions = async () => {
    try {
      const sessionList = await sessionService.listSessions(user.session_token);
      setSessions(sessionList);
    } catch (err) {
      console.error('Failed to load sessions:', err);
    }
  };

  const createNewSession = async (type: 'main' | 'project', projName?: string) => {
    try {
      const session = await sessionService.createSession(
        user.session_token,
        type,
        projName,
        selectedModel
      );
      setSessions([...sessions, session]);
      setCurrentSession(session);
      setMessages([]);
      setShowProjectDialog(false);
      setProjectName('');
      setSessionStats(null);
    } catch (err) {
      console.error('Failed to create session:', err);
    }
  };

  const loadSessionStats = async (sessionId: string) => {
    try {
      const stats = await statsService.getTokenStats(user.session_token, sessionId);
      setSessionStats(stats);
    } catch (err) {
      console.error('Failed to load session stats:', err);
    }
  };

  const loadUserStats = async () => {
    try {
      const stats = await statsService.getTokenStats(user.session_token);
      setUserStats(stats);
    } catch (err) {
      console.error('Failed to load user stats:', err);
    }
  };

  const sendMessage = async () => {
    if (!input.trim() || !currentSession || loading) return;

    const userMessage: Message = {
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    };

    setMessages([...messages, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const eventSource = chatService.sendMessage(
        user.session_token,
        currentSession.session_id,
        input,
        selectedModel
      );

      let assistantContent = '';
      const blocks: MessageBlock[] = [];
      let usage: TokenUsage | undefined;

      eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === 'text') {
          assistantContent += data.content;
          blocks.push({ type: 'text', content: data.content });
        } else if (data.type === 'tool_use') {
          blocks.push({
            type: 'tool_use',
            tool: data.tool,
            input: data.input,
          });
        } else if (data.type === 'tool_result') {
          blocks.push({
            type: 'tool_result',
            tool: data.tool,
            output: data.output,
          });
        } else if (data.type === 'thinking') {
          blocks.push({
            type: 'thinking',
            content: data.content,
          });
        } else if (data.type === 'usage') {
          usage = {
            input_tokens: data.input_tokens,
            output_tokens: data.output_tokens,
            total_tokens: data.input_tokens + data.output_tokens,
          };
        }

        setMessages((prev) => {
          const newMessages = [...prev];
          const lastMessage = newMessages[newMessages.length - 1];
          if (lastMessage && lastMessage.role === 'assistant') {
            lastMessage.content = assistantContent;
            lastMessage.blocks = [...blocks];
            if (usage) lastMessage.usage = usage;
          } else {
            newMessages.push({
              role: 'assistant',
              content: assistantContent,
              timestamp: new Date().toISOString(),
              blocks: [...blocks],
              usage,
            });
          }
          return newMessages;
        });
      };

      eventSource.addEventListener('done', () => {
        eventSource.close();
        setLoading(false);
        if (currentSession) {
          loadSessionStats(currentSession.session_id);
        }
      });

      eventSource.onerror = () => {
        eventSource.close();
        setLoading(false);
      };
    } catch (err) {
      console.error('Failed to send message:', err);
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', height: '100vh' }}>
      <div style={{ width: '250px', borderRight: '1px solid #ccc', padding: '20px' }}>
        <div style={{ marginBottom: '20px' }}>
          <strong>{user.username}</strong>
          <button onClick={onLogout} style={{ marginLeft: '10px', fontSize: '12px' }}>
            Logout
          </button>
        </div>

        <div style={{ marginBottom: '20px' }}>
          <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px' }}>
            Model
          </label>
          <select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            style={{ width: '100%', padding: '5px' }}
          >
            {models.map((model) => (
              <option key={model.id} value={model.id}>
                {model.name}
              </option>
            ))}
          </select>
        </div>

        <button onClick={() => createNewSession('main')} style={{ width: '100%', padding: '10px', marginBottom: '10px' }}>
          New Main Session
        </button>

        <button onClick={() => setShowProjectDialog(true)} style={{ width: '100%', padding: '10px', marginBottom: '20px' }}>
          New Project Session
        </button>

        {showProjectDialog && (
          <div style={{ marginBottom: '20px', padding: '10px', border: '1px solid #ccc', backgroundColor: '#f9f9f9' }}>
            <label style={{ display: 'block', marginBottom: '5px', fontSize: '12px' }}>
              Project Name
            </label>
            <input
              type="text"
              value={projectName}
              onChange={(e) => setProjectName(e.target.value)}
              placeholder="my-project"
              style={{ width: '100%', padding: '5px', marginBottom: '10px' }}
            />
            <div style={{ display: 'flex', gap: '5px' }}>
              <button
                onClick={() => createNewSession('project', projectName)}
                disabled={!projectName.trim()}
                style={{ flex: 1, padding: '5px', fontSize: '12px' }}
              >
                Create
              </button>
              <button
                onClick={() => {
                  setShowProjectDialog(false);
                  setProjectName('');
                }}
                style={{ flex: 1, padding: '5px', fontSize: '12px' }}
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        {currentSession && (
          <div style={{ marginBottom: '20px', padding: '10px', backgroundColor: '#e8f5e9', fontSize: '11px' }}>
            <div><strong>Type:</strong> {currentSession.type}</div>
            <div style={{ marginTop: '5px', wordBreak: 'break-all' }}>
              <strong>Dir:</strong> {currentSession.working_dir}
            </div>
            {sessionStats && (
              <div style={{ marginTop: '10px', borderTop: '1px solid #c8e6c9', paddingTop: '5px' }}>
                <div><strong>Session Tokens:</strong></div>
                <div>In: {sessionStats.input_tokens}</div>
                <div>Out: {sessionStats.output_tokens}</div>
                <div>Total: {sessionStats.total_tokens}</div>
              </div>
            )}
          </div>
        )}

        <button
          onClick={() => {
            setShowStatsPage(true);
            loadUserStats();
          }}
          style={{ width: '100%', padding: '8px', marginBottom: '20px', fontSize: '12px' }}
        >
          📊 View Stats
        </button>

        <div>
          <strong>Sessions</strong>
          <div style={{ marginTop: '10px' }}>
            {sessions.map((session) => (
              <div
                key={session.session_id}
                onClick={() => {
                  setCurrentSession(session);
                  setMessages([]);
                }}
                style={{
                  padding: '8px',
                  cursor: 'pointer',
                  backgroundColor: currentSession?.session_id === session.session_id ? '#e0e0e0' : 'transparent',
                  marginBottom: '5px',
                  fontSize: '12px',
                  borderLeft: session.type === 'project' ? '3px solid #2196F3' : '3px solid #4CAF50',
                }}
              >
                <div>{session.session_hash}</div>
                <div style={{ fontSize: '10px', color: '#666', marginTop: '2px' }}>
                  {session.type}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
          {showStatsPage ? (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
                <h2>Token Usage Statistics</h2>
                <button onClick={() => setShowStatsPage(false)} style={{ padding: '8px 16px' }}>
                  Back to Chat
                </button>
              </div>

              {userStats && (
                <div>
                  <div style={{ marginBottom: '30px', padding: '20px', backgroundColor: '#f5f5f5', borderRadius: '8px' }}>
                    <h3>User-Level Totals</h3>
                    <div style={{ fontSize: '16px', marginTop: '10px' }}>
                      <div>Input Tokens: {userStats.input_tokens.toLocaleString()}</div>
                      <div>Output Tokens: {userStats.output_tokens.toLocaleString()}</div>
                      <div><strong>Total Tokens: {userStats.total_tokens.toLocaleString()}</strong></div>
                    </div>

                    {userStats.by_model && Object.keys(userStats.by_model).length > 0 && (
                      <div style={{ marginTop: '20px' }}>
                        <h4>By Model:</h4>
                        {Object.entries(userStats.by_model).map(([model, usage]) => (
                          <div key={model} style={{ marginTop: '10px', padding: '10px', backgroundColor: '#fff', borderRadius: '4px' }}>
                            <div><strong>{model}</strong></div>
                            <div style={{ fontSize: '14px', marginTop: '5px' }}>
                              In: {usage.input_tokens.toLocaleString()} /
                              Out: {usage.output_tokens.toLocaleString()} /
                              Total: {usage.total_tokens.toLocaleString()}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div style={{ marginBottom: '20px' }}>
                    <h3>Project-Level Stats</h3>
                    <div style={{ fontSize: '14px', color: '#666', marginTop: '10px' }}>
                      Use the session list to view individual session statistics in the sidebar.
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : !currentSession ? (
            <div style={{ textAlign: 'center', marginTop: '50px', color: '#666' }}>
              Create or select a session to start chatting
            </div>
          ) : (
            <>
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  style={{
                    marginBottom: '20px',
                    padding: '10px',
                    backgroundColor: msg.role === 'user' ? '#f0f0f0' : '#fff',
                    borderLeft: msg.role === 'assistant' ? '3px solid #4CAF50' : 'none',
                  }}
                >
                  <strong>{msg.role === 'user' ? 'You' : 'Assistant'}:</strong>
                  <div style={{ marginTop: '5px' }}>
                    {msg.blocks && msg.blocks.length > 0 ? (
                      msg.blocks.map((block, blockIdx) => (
                        <MessageBlockDisplay key={blockIdx} block={block} />
                      ))
                    ) : (
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                    )}
                  </div>
                  {msg.usage && (
                    <div style={{ marginTop: '10px', fontSize: '11px', color: '#666', borderTop: '1px solid #eee', paddingTop: '5px' }}>
                      📊 Tokens: {msg.usage.input_tokens} in / {msg.usage.output_tokens} out / {msg.usage.total_tokens} total
                    </div>
                  )}
                </div>
              ))}
              <div ref={messagesEndRef} />
            </>
          )}
        </div>

        {currentSession && (
          <div style={{ borderTop: '1px solid #ccc', padding: '20px' }}>
            <div style={{ display: 'flex', gap: '10px' }}>
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                disabled={loading}
                placeholder="Type your message..."
                style={{ flex: 1, padding: '10px', fontSize: '14px' }}
              />
              <button onClick={sendMessage} disabled={loading || !input.trim()} style={{ padding: '10px 20px' }}>
                Send
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
