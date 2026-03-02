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

### Installation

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

### Running the Service

```bash
uv run uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

## Development

### Type Checking

```bash
uv run mypy app
```

### Linting

```bash
uv run ruff check app
```

### Testing

```bash
uv run pytest
```

## Project Structure

```
claude-agent-service/
├── app/              # Application code
├── tests/            # Test files
├── users/            # User data directories (created at runtime)
├── pyproject.toml    # Project dependencies and configuration
└── README.md         # This file
```

## API Endpoints

See `/docs` for interactive API documentation.

## License

MIT
