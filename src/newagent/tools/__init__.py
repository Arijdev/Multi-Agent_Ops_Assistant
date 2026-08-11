from newagent.tools.email import get_email_tools
from newagent.tools.google_workspace import get_google_workspace_tools
from newagent.tools.search import get_search_tools


def get_all_tools():
    # Return search, email, and Google Workspace tools.
    return get_search_tools() + get_email_tools() + get_google_workspace_tools()
