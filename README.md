# Claude Agent Service

Multi-tenant Claude Agent service with FastAPI, supporting project management, session management, and model switching.

## Features

- Multi-tenant user management
- Project and session isolation
- Claude SDK integration with model switching
- Token usage tracking
- WebSocket support for streaming responses

## Setup

### Prerequisites

- Python 3.11+
- [uv](https://github.com/astral-sh/uv) package manager
- Node.js 18+ (for frontend)

### Backend Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd claude-agent-service
```

2. Install dependencies with uv:
```bash
uv sync
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### Running the Backend Service

```bash
uv run uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:5173` (default Vite port)

#### Frontend Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run preview` - Preview production build
- `npm run typecheck` - Run TypeScript type checking

#### Frontend Tech Stack

- React 19.2.4 + TypeScript
- Vite (build tool)
- Axios (HTTP client)
- react-markdown (Markdown rendering)
- Prism.js (code syntax highlighting)

## Development

### Backend Development

#### Type Checking

```bash
uv run mypy app
```

#### Linting

```bash
uv run ruff check app
```

#### Testing

```bash
uv run pytest
```

### Frontend Development

See Frontend Scripts section above for available commands.

## Project Structure

```
claude-agent-service/
├── app/              # Backend application code
├── frontend/         # Frontend React application
│   ├── src/         # Frontend source code
│   ├── dist/        # Production build output
│   └── package.json # Frontend dependencies
├── tests/            # Backend test files
├── users/            # User data directories (created at runtime)
├── pyproject.toml    # Backend dependencies and configuration
└── README.md         # This file
```

## API Endpoints

See `/docs` for interactive API documentation.

## License

MIT
