import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from pydantic import BaseModel, Field

from newagent.agent import build_agent
from newagent.config import settings
from newagent.tools import get_all_tools
from newagent.tools.google_workspace import exchange_google_auth_code, get_google_auth_url, google_workspace_authorized

STATIC_DIR = Path(__file__).resolve().parent.parent.parent / "static"

app = FastAPI(title="NewAgent", description="Agentic AI chat with Gemini and tools")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    thread_id: str | None = None


class ToolCallInfo(BaseModel):
    name: str
    args: dict
    result: str | None = None


class ChatResponse(BaseModel):
    thread_id: str
    reply: str
    tool_calls: list[ToolCallInfo] = []


class NewThreadResponse(BaseModel):
    thread_id: str


def _extract_tool_calls(messages) -> list[ToolCallInfo]:
    tool_results: dict[str, str] = {}
    for msg in messages:
        if isinstance(msg, ToolMessage):
            tool_results[msg.tool_call_id] = str(msg.content)

    calls: list[ToolCallInfo] = []
    for msg in messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for call in msg.tool_calls:
                call_id = call.get("id", "")
                calls.append(
                    ToolCallInfo(
                        name=call["name"],
                        args=call.get("args", {}),
                        result=tool_results.get(call_id) if call_id else None,
                    )
                )
    return calls


def _last_ai_reply(messages) -> str:
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content:
            if isinstance(msg.content, str):
                return msg.content
            if isinstance(msg.content, list):
                parts = []
                for block in msg.content:
                    if isinstance(block, str):
                        parts.append(block)
                    elif isinstance(block, dict) and block.get("type") == "text":
                        parts.append(block.get("text", ""))
                return "\n".join(parts).strip()
    return "I couldn't generate a response."


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "gemini_configured": bool(settings.google_api_key),
        "serpapi_configured": bool(settings.serpapi_api_key),
        "email_configured": bool(settings.email_address and settings.email_password),
        "google_workspace_configured": google_workspace_authorized(),
    }


@app.get("/api/tools")
async def list_tools():
    return [
        {"name": tool.name, "description": tool.description.strip()}
        for tool in get_all_tools()
    ]


@app.get("/api/google/auth")
async def google_auth(request: Request):
    try:
        redirect_uri = settings.google_oauth_redirect_uri or str(request.url_for("google_callback"))
        return get_google_auth_url(redirect_uri=redirect_uri)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/google/authorize")
async def google_authorize(request: Request):
    try:
        redirect_uri = settings.google_oauth_redirect_uri or str(request.url_for("google_callback"))
        auth_payload = get_google_auth_url(redirect_uri=redirect_uri)
        return RedirectResponse(auth_payload["auth_url"])
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/google/callback")
async def google_callback(code: str | None = None, state: str | None = None):
    if not code:
        raise HTTPException(status_code=400, detail="Missing Google OAuth code parameter.")
    try:
        exchange_google_auth_code(code, state)
        return {"detail": "Google Workspace authorized successfully."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/threads", response_model=NewThreadResponse)
async def new_thread():
    return NewThreadResponse(thread_id=str(uuid.uuid4()))


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    thread_id = request.thread_id or str(uuid.uuid4())

    try:
        agent = get_agent()
        result = agent.invoke(
            {"messages": [HumanMessage(content=request.message)]},
            config={"configurable": {"thread_id": thread_id}},
        )
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent error: {exc}") from exc

    messages = result.get("messages", [])
    return ChatResponse(
        thread_id=thread_id,
        reply=_last_ai_reply(messages),
        tool_calls=_extract_tool_calls(messages),
    )


def main() -> None:
    import uvicorn

    uvicorn.run("newagent.main:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()

