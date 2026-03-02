**我想做一个fastapi部署的claude agent，具体来说如下**

1. 使用python claude agent sdk作为调用claude agent的核心。
2. 使用fastapi serve claude agent。
3. 支持多租户，不同的用户在不同的文件夹，下面有对应的.claude/文件夹和工作目录workspace/、projects/
4. 开启新的项目时，应该让用户指定项目名称，由此创建对应的项目文件夹，一个项目可以有不同的聊天。项目文件夹内的PROJECT.md存储的是项目信息，SESSIONS.md存储的是不同聊天对应的信息，sessions/存储的是不同sessions的聊天记录。sessions/内按照哈希值.json系统自动存储聊天记录，而PROJECT.md和SESSIONS.md是需要claude agent在聊天过程中逐步更新的。
5. 开启正常聊天时，使用的是作为main线程的agent，claude agent在用户目录下工作，AGENTS.md存储的是整体的工作目录信息，SESSIONS.md和sessions/同上。和项目线程不一样的地方在于，这个main线程是可以访问不同项目的信息，意味着有着更高的scope，这也是AGENTS.md的作用所在。
6. 此外，claude agent需要支持不同模型的切换和调用，具体参考https://github.com/musistudio/claude-code-router
7. 前端使用流行的chat框架，支持上述的多租户、main和projects的需求，需要把agent执行的过程也显示，最好支持markdown显示和流式显示。

**工作目录如下所示**

users/alice/
- .claude/
- AGENTS.md
- SESSIONS.md
- sessions/
- workspace/
- projects/xxx/
  - PROJECT.md
  - SESSIONS.md
  - sessions/

**注意**

1. claude agent相关的sdk和示例可以参考之前我实现的代码refs/claude_agent.py
2. 后端使用uv进行环境管理，前端使用npm进行环境管理

