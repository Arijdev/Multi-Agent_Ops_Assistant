# NewAgent

NewAgent is a lightweight AI chat agent prototype built with FastAPI, LangChain, and a static web UI. It combines a Gemini-like chat experience with a small tool ecosystem and optional Google Workspace integration.

![NewAgent screenshot](static/Screenshot.png)

## Features

- Clean two-column chat UI with a persistent message input bar
- FastAPI backend serving the chatbot and tool endpoints
- Optional Google Workspace OAuth support for workspace tools
- Modular agent architecture using LangChain tools
- Includes a static frontend and optional dashboard/backend folders for extension

## Tech Stack

- Python 3.12+
- FastAPI
- LangChain
- Tailwind CSS (via CDN)
- Static frontend in `static/`
- Optional Node.js dashboard in `dashboard/`

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/newagent.git
cd newagent
```

### 2. Install Python dependencies

If you are using a virtual environment, activate it first.

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Run the app

```bash
uv run python -m newagent.main
```

Then open `http://127.0.0.1:8000` in your browser.

## Optional Google Workspace Setup

To enable Google Workspace authorization, place your OAuth client secret file in the project root as `client_secret.json`.

Alternatively, configure the following environment variables in a `.env` file:

```env
GOOGLE_OAUTH_CLIENT_SECRETS=client_secret.json
GOOGLE_OAUTH_REDIRECT_URI=http://127.0.0.1:8000/api/google/callback
```

Your OAuth client must include `http://127.0.0.1:8000/api/google/callback` as an authorized redirect URI in the Google Cloud console.

### OAuth flow

1. Start the FastAPI app
2. Visit `/api/google/auth` or `/api/google/authorize`
3. Authorize the app in Google
4. The callback endpoint stores the token

## Project Structure

- `src/newagent/` — Python backend source code
- `static/` — frontend HTML, CSS, and client-side JS
- `dashboard/` — optional Node.js dashboard UI
- `node_backend/` — optional Node.js backend utilities
- `requirements.txt` — Python dependencies
- `pyproject.toml` — Python package metadata and scripts

## Development

- Edit `static/index.html` and `static/style.css` to customize the chat UI
- Backend routes are in `src/newagent/main.py`
- Agent and tool configuration lives in `src/newagent/agent.py` and `src/newagent/tools/`

## Useful Commands

```bash
uv run python -m newagent.main
python -m pip install -r requirements.txt
```

## Notes

- The current UI is crafted for a compact two-column chat layout with a sticky input bar.
- The app is intended as a prototype and can be extended with more tools or a richer dashboard.

## License

This repository does not include a license file. Add one if you want to publish it publicly.

