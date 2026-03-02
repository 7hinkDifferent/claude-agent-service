import { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import Prism from 'prismjs';
import 'prismjs/themes/prism.css';
import { sessionService, modelService, chatService } from '../services/api';
import type { User, Session, Message, Model, MessageBlock } from '../types';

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
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadModels();
    loadSessions();
  }, []);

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
    } catch (err) {
      console.error('Failed to create session:', err);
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
        }

        setMessages((prev) => {
          const newMessages = [...prev];
          const lastMessage = newMessages[newMessages.length - 1];
          if (lastMessage && lastMessage.role === 'assistant') {
            lastMessage.content = assistantContent;
            lastMessage.blocks = [...blocks];
          } else {
            newMessages.push({
              role: 'assistant',
              content: assistantContent,
              timestamp: new Date().toISOString(),
              blocks: [...blocks],
            });
          }
          return newMessages;
        });
      };

      eventSource.addEventListener('done', () => {
        eventSource.close();
        setLoading(false);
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
          </div>
        )}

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
          {!currentSession ? (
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
