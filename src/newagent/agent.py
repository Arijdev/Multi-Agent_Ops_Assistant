from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent

from newagent.config import settings
from newagent.tools import get_all_tools

SYSTEM_PROMPT = """You are a helpful AI assistant with access to tools.

You can:
- Search Google for current information using google_search
- Manage Gmail via list_emails, read_email, send_email, and write_email_draft
- Manage Google Workspace via calendar, Docs, and Sheets tools

Guidelines:
- Use tools when they help answer the user accurately
- Before sending an email, confirm the recipient, subject, and body with the user
- Summarize search results clearly with sources when relevant
- If a tool is not configured, explain what API keys or credentials are needed
"""


def build_agent():
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is required. Set it in your .env file.")

    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0.3,
    )

    memory = MemorySaver()
    return create_react_agent(
        llm,
        tools=get_all_tools(),
        checkpointer=memory,
        prompt=SYSTEM_PROMPT,
    )
