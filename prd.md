# Claude Agent Service - 产品需求文档 (PRD)

## 1. 项目概述

基于 FastAPI 和 Claude Agent SDK 构建的多租户 Claude Agent 服务，支持项目管理、会话管理和模型切换。

## 2. 核心功能

### 2.1 多租户架构

**用户管理**
- 用户注册/登录：仅需用户名，无需密码
- 每个用户拥有独立的工作目录
- 用户隔离：文件系统级别的权限控制

**用户目录结构**
```
users/{username}/
├── .claude/              # Claude 配置目录
├── AGENTS.md            # 全局工作目录信息
├── SESSIONS.md          # Main 线程会话索引
├── sessions/            # Main 线程会话记录
│   └── {hash}.json     # 会话历史（系统自动生成）
├── workspace/           # 用户工作空间
└── projects/            # 项目目录
    └── {project_name}/
        ├── PROJECT.md   # 项目信息（Agent 维护）
        ├── SESSIONS.md  # 项目会话索引（Agent 维护）
        └── sessions/    # 项目会话记录
            └── {hash}.json
```

### 2.2 会话类型

**Main 线程（全局会话）**
- 工作目录：`users/{username}/workspace/`
- 可访问所有项目信息
- 适用于跨项目操作和全局管理
- AGENTS.md 记录整体工作目录信息

**Project 线程（项目会话）**
- 工作目录：`users/{username}/projects/{project_name}/`
- 仅访问当前项目范围
- 创建项目时需指定项目名称
- PROJECT.md 由 Agent 在聊天过程中逐步更新

### 2.3 会话管理

**会话创建**
- Main 线程：直接创建，无需额外参数
- Project 线程：需指定项目名称，自动创建项目目录

**会话存储**
- `sessions/{hash}.json`：系统自动存储完整聊天记录
- `SESSIONS.md`：Agent 维护的会话索引和元信息
- 会话哈希：基于时间戳和随机数生成

**会话历史**
- 所有历史对话可复用
- 支持跨会话的上下文延续

### 2.4 模型切换

**切换时机**
- 每次发送消息前可切换模型
- 支持会话级别的模型配置

**支持的模型**
参考 [claude-code-router](https://github.com/musistudio/claude-code-router)：
- Claude Opus 4.6
- Claude Sonnet 4.6
- Claude Haiku 4.5
- 其他兼容模型

**历史对话处理**
- 模型切换不影响历史对话
- 所有历史消息在新模型下可复用

### 2.5 Token 统计

**统计维度**
- 每次请求的 token 消耗
- 会话级别的累计统计
- 用户级别的总消耗

**统计内容**
- Input tokens
- Output tokens
- Total tokens
- 按模型分类统计

## 3. API 设计

### 3.1 用户相关

**POST /api/users/register**
```json
{
  "username": "alice"
}
```
返回：
```json
{
  "user_id": "uuid",
  "username": "alice",
  "created_at": "2026-03-02T10:00:00Z"
}
```

**POST /api/users/login**
```json
{
  "username": "alice"
}
```
返回：
```json
{
  "user_id": "uuid",
  "username": "alice",
  "token": "session_token"
}
```

### 3.2 项目管理

**POST /api/projects/create**
```json
{
  "project_name": "my-project"
}
```

**GET /api/projects/list**
返回用户所有项目列表

**GET /api/projects/{project_name}/info**
返回项目详情（PROJECT.md 内容）

### 3.3 会话管理

**POST /api/sessions/create**
```json
{
  "type": "main" | "project",
  "project_name": "my-project"  // type=project 时必填
}
```
返回：
```json
{
  "session_id": "uuid",
  "type": "main",
  "working_dir": "/users/alice/workspace/",
  "created_at": "2026-03-02T10:00:00Z"
}
```

**GET /api/sessions/list**
```json
{
  "type": "main" | "project" | "all",
  "project_name": "my-project"  // 可选
}
```

**GET /api/sessions/{session_id}/history**
返回会话历史记录

### 3.4 消息发送

**POST /api/chat/send**
```json
{
  "session_id": "uuid",
  "message": "用户消息内容",
  "model": "claude-opus-4-6",  // 可选，不传则使用默认模型
  "files": []  // 可选，上传的文件
}
```

**响应格式（SSE 流式）**
```
event: agent_event
data: {"type": "text", "content": "Agent 回复内容"}

event: agent_event
data: {"type": "tool_use", "tool": "Read", "input": {...}}

event: agent_event
data: {"type": "tool_result", "tool": "Read", "output": "..."}

event: agent_event
data: {"type": "thinking", "content": "思考过程"}

event: done
data: {"tokens": {"input": 100, "output": 200, "total": 300}}
```

### 3.5 模型管理

**GET /api/models/list**
返回支持的模型列表

**POST /api/models/switch**
```json
{
  "session_id": "uuid",
  "model": "claude-sonnet-4-6"
}
```

### 3.6 统计信息

**GET /api/stats/tokens**
```json
{
  "session_id": "uuid",  // 可选
  "project_name": "my-project"  // 可选
}
```
返回 token 消耗统计

## 4. Agent 执行细节展示

基于 Claude Agent SDK 返回的消息类型：

**展示内容**
- `AssistantMessage`：Agent 的文本回复
- `TextBlock`：文本内容块
- `ToolUseBlock`：工具调用（Read, Write, Edit, Bash, Grep 等）
- `ToolResultBlock`：工具执行结果
- `ThinkingBlock`：Agent 的思考过程（如果启用）

**前端展示要求**
- 支持 Markdown 渲染
- 支持流式显示
- 代码块高亮
- 工具调用可折叠展示
- 区分不同消息类型的样式

## 5. 技术栈

### 5.1 后端
- **框架**：FastAPI
- **Agent SDK**：claude-agent-sdk
- **环境管理**：uv
- **异步支持**：asyncio
- **流式响应**：SSE (Server-Sent Events)

### 5.2 前端
- **环境管理**：npm
- **Chat 框架**：待选择（推荐 ChatUI、react-chat-elements 等）
- **Markdown 渲染**：react-markdown 或类似库
- **代码高亮**：prism.js 或 highlight.js

### 5.3 数据存储
- **用户数据**：文件系统 + JSON
- **会话状态**：内存 + 文件持久化
- **配置文件**：Markdown + JSON

## 6. 数据持久化策略

### 6.1 自动持久化
- 会话记录：每次消息交互后自动保存到 `sessions/{hash}.json`
- Token 统计：实时更新到会话元数据

### 6.2 Agent 维护
- `AGENTS.md`：Agent 更新全局工作目录信息
- `PROJECT.md`：Agent 更新项目信息
- `SESSIONS.md`：Agent 更新会话索引

### 6.3 并发控制
- 文件锁机制：防止同时写入冲突
- 会话级别锁：同一会话的请求串行处理

## 7. 错误处理

### 7.1 Agent 执行错误
- 捕获工具调用失败
- 返回错误信息给前端
- 保留会话状态，允许重试

### 7.2 超时处理
- Agent 执行超时：默认 5 分钟
- 可配置的超时时间
- 超时后返回部分结果

### 7.3 资源限制
- 单个会话最大消息数
- 单个文件最大上传大小
- 并发会话数限制

## 8. 部署方案

### 8.1 本地部署（初期）
- 直接运行 FastAPI 服务
- 前端开发服务器
- 数据存储在本地文件系统

### 8.2 配置管理
- 环境变量：API keys、模型配置
- 配置文件：用户目录、资源限制
- 日志配置：开发/生产环境

### 8.3 后续扩展
- Docker 容器化
- 云端部署
- 数据库支持

## 9. 安全性考虑

### 9.1 用户隔离
- 文件系统路径验证
- 禁止跨用户访问
- 工作目录沙箱

### 9.2 API 安全
- Session token 验证
- 请求速率限制（可选）
- 输入验证和清理

### 9.3 敏感信息
- API keys 存储在环境变量
- 不在日志中记录敏感信息

## 10. 开发优先级

### Phase 1: 核心功能
1. 用户注册/登录（无密码）
2. Main 线程会话创建和消息发送
3. Agent 执行和流式响应
4. 基础前端界面

### Phase 2: 项目管理
1. 项目创建和管理
2. Project 线程会话
3. PROJECT.md 和 SESSIONS.md 维护

### Phase 3: 增强功能
1. 模型切换
2. Token 统计
3. 会话历史查看
4. 文件上传支持

### Phase 4: 优化和扩展
1. 性能优化
2. 错误处理完善
3. 前端体验优化
4. 部署方案完善

## 11. 参考资料

- Claude Agent SDK 实现：`refs/claude_agent.py`
- 模型路由方案：https://github.com/musistudio/claude-code-router
- 初始需求：`init.md`
