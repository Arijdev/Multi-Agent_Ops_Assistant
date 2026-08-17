# Multi-Agent Ops Assistant

A production-ready AI operations assistant built with **FastAPI**, **LangGraph**, and **LangChain**. It provides a conversational interface powered by Google Gemini and a rich set of tools for managing Gmail, Google Calendar, Google Docs, Google Sheets, Google Drive, Google Analytics (GA4), and web search — all through a clean static web UI.

![App screenshot](static/Screenshot.png)

---

## Features

- **Conversational AI** — Powered by Google Gemini via LangChain + LangGraph ReAct agent with persistent in-memory thread history
- **Google Workspace Integration** — OAuth 2.0 flow to access Calendar, Docs, Sheets, Drive, and Analytics
- **Gmail / IMAP Email** — List, read, send, and draft emails via IMAP/SMTP
- **Google Analytics (GA4)** — List GA4 properties, run historical reports, and fetch real-time data
- **Web Search** — SerpAPI-powered Google search tool
- **Static Web UI** — Clean two-column chat interface with a sticky input bar
- **Modular tool architecture** — Tools are organized by domain and registered via a central registry

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.12+, FastAPI, Uvicorn |
| **Agent** | LangGraph (`create_react_agent`), LangChain, LangChain-Google-GenAI |
| **LLM** | Google Gemini (`gemini-2.0-flash` by default) |
| **Google APIs** | google-api-python-client, google-auth-oauthlib |
| **Analytics** | google-analytics-data, google-analytics-admin |
| **Email** | IMAP + SMTP (standard library) |
| **Search** | SerpAPI via `requests` |
| **Package Manager** | [uv](https://github.com/astral-sh/uv) |
| **Frontend** | Vanilla HTML/CSS/JS in `static/` |

---

## Project Structure

```
.
├── src/newagent/
│   ├── main.py                  # FastAPI app, routes, static file serving
│   ├── agent.py                 # LangGraph ReAct agent setup
│   ├── config.py                # Pydantic settings (reads from .env)
│   └── tools/
│       ├── __init__.py          # Tool registry — get_all_tools()
│       ├── google_workspace.py  # Calendar, Docs, Sheets, Drive, GA4, OAuth helpers
│       ├── email.py             # IMAP/SMTP Gmail tools
│       └── search.py            # SerpAPI web search tool
├── static/                      # Frontend HTML, CSS, JS
├── dashboard/                   # Optional Node.js dashboard UI
├── node_backend/                # Optional Node.js backend utilities
├── pyproject.toml               # Python package metadata and dependencies
├── .env.example                 # Environment variable template
└── client_secret.json           # Google OAuth client secret (not committed)
```

---

## Available Tools

### Web Search
| Tool | Description |
|---|---|
| `google_search` | Search Google via SerpAPI and return summarized results |

### Email (Gmail / IMAP)
| Tool | Description |
|---|---|
| `list_emails` | List recent emails from inbox |
| `read_email` | Read the full content of an email by ID |
| `send_email` | Send an email via SMTP |
| `write_email_draft` | Compose a draft without sending |

### Google Calendar
| Tool | Description |
|---|---|
| `list_calendar_events` | List upcoming calendar events |
| `create_calendar_event` | Create a new event with optional attendees |

### Google Docs
| Tool | Description |
|---|---|
| `list_google_docs` | List Docs files in your Drive |
| `create_google_doc` | Create a new Doc with optional content |
| `read_google_doc` | Read the text content of a Doc by ID |

### Google Sheets
| Tool | Description |
|---|---|
| `list_spreadsheets` | List Sheets files in your Drive |
| `create_spreadsheet` | Create a new Spreadsheet |
| `read_spreadsheet` | Read values from a Sheet range |
| `write_spreadsheet` | Write rows to a Sheet range |

### Google Analytics (GA4)
| Tool | Description |
|---|---|
| `list_ga_properties` | List all accessible GA4 properties |
| `get_ga_report` | Run a historical report (sessions, users, pageviews, etc.) |
| `get_ga_realtime` | Fetch real-time active users and dimensions |

---

## Getting Started

### 1. Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv#installation) package manager
- A Google Cloud project with OAuth 2.0 credentials
- (Optional) A SerpAPI key for web search

### 2. Clone the repository

```bash
git clone https://github.com/<your-username>/multi-agent-ops-assistant.git
cd multi-agent-ops-assistant
```

### 3. Install dependencies

```bash
uv sync
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

```env
# Required — Gemini LLM
GOOGLE_API_KEY="YOUR_GOOGLE_API_KEY"
GEMINI_MODEL=gemini-2.0-flash

# Optional — Web search via SerpAPI
SERPAPI_API_KEY="YOUR_SERPAPI_API_KEY"

# Google Workspace OAuth
GOOGLE_OAUTH_CLIENT_SECRETS="client_secret.json"
GOOGLE_OAUTH_REDIRECT_URI="http://127.0.0.1:8000/api/google/callback"
GOOGLE_OAUTH_TOKEN_FILE=".google_token.json"

# Email (Gmail — use an App Password)
EMAIL_ADDRESS="your.email@example.com"
EMAIL_PASSWORD="YOUR_APP_PASSWORD"
EMAIL_IMAP_HOST=imap.gmail.com
EMAIL_IMAP_PORT=993
EMAIL_SMTP_HOST=smtp.gmail.com
EMAIL_SMTP_PORT=587
```

### 5. Set up Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/) and navigate to APIs & Services > Credentials
2. Create an **OAuth 2.0 Client ID** (Web application type)
3. Add `http://127.0.0.1:8000/api/google/callback` as an authorized redirect URI
4. Download the JSON and save it as `client_secret.json` in the project root
5. Enable the following APIs in your project:
   - Google Calendar API
   - Google Docs API
   - Google Sheets API
   - Google Drive API
   - Google Analytics Data API
   - Google Analytics Admin API

### 6. Run the app

```bash
uv run python -m newagent.main
```

Open `http://127.0.0.1:8000` in your browser.

### 7. Authorize Google Workspace

Navigate to `http://127.0.0.1:8000/api/google/auth` and complete the OAuth flow. The token is saved to `.google_token.json`.

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Serves the chat UI |
| `POST` | `/api/threads` | Create a new conversation thread |
| `POST` | `/api/chat` | Send a message to the agent |
| `GET` | `/api/health` | Health check |
| `GET` | `/api/google/auth` | Start Google OAuth flow |
| `GET` | `/api/google/callback` | OAuth callback (redirect URI) |
| `GET` | `/api/google/status` | Check authorization status |

---

## Development

- **Backend routes** — `src/newagent/main.py`
- **Agent configuration** — `src/newagent/agent.py`
- **Settings / env vars** — `src/newagent/config.py`
- **Tools** — `src/newagent/tools/`
- **Frontend** — `static/`

To add a new tool, decorate a function with `@tool` in the appropriate file under `src/newagent/tools/` and register it in `src/newagent/tools/__init__.py`.

---

## License

This repository does not include a license file. Add one if you intend to publish it publicly.
