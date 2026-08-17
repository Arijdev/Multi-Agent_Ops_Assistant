import json
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from langchain_core.tools import tool

from newagent.config import settings

SCOPES = [
    "https://www.googleapis.com/auth/calendar",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/analytics.readonly",
]

_FLOW_STATE_DIR = Path(settings.google_oauth_token_file).expanduser().parent / ".google_oauth_flow"


def _flow_state_path(state: str) -> Path:
    safe_state = state.replace("/", "_")
    return _FLOW_STATE_DIR / f"{safe_state}.json"


def _save_flow_state(state: str, code_verifier: str | None, redirect_uri: str) -> None:
    _FLOW_STATE_DIR.mkdir(parents=True, exist_ok=True)
    path = _flow_state_path(state)
    print(f"[google_oauth] saving flow state to {path}")
    _flow_state_path(state).write_text(
        json.dumps({"code_verifier": code_verifier, "redirect_uri": redirect_uri}),
        encoding="utf-8",
    )


def _load_flow_state(state: str) -> dict[str, str | None] | None:
    path = _flow_state_path(state)
    if not path.exists():
        print(f"[google_oauth] flow state file not found: {path}")
        return None

    data = json.loads(path.read_text(encoding="utf-8"))
    # Keep the file for debugging and possible retries. Do not unlink immediately.
    print(f"[google_oauth] loaded flow state from {path}")
    return data


def _client_secrets_path() -> Path:
    path = Path(settings.google_oauth_client_secrets).expanduser()
    if not path.exists():
        raise FileNotFoundError(
            f"Google OAuth client secrets file not found at {path}. "
            "Set GOOGLE_OAUTH_CLIENT_SECRETS in .env or place client_secret.json in the project root."
        )
    return path


def _token_path() -> Path:
    return Path(settings.google_oauth_token_file).expanduser()


def _save_credentials(credentials: Any) -> None:
    token_path = _token_path()
    token_path.parent.mkdir(parents=True, exist_ok=True)
    # Some credential implementations may not strictly match google.oauth2.credentials.Credentials
    # so accept Any here. Prefer using `to_json()` when available so the standard format is stored.
    if hasattr(credentials, "to_json"):
        token_path.write_text(credentials.to_json(), encoding="utf-8")
    else:
        token_path.write_text(json.dumps({"token": getattr(credentials, "token", None)}), encoding="utf-8")


def _load_credentials() -> Credentials | None:
    token_path = _token_path()
    if not token_path.exists():
        return None

    credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        _save_credentials(credentials)

    if not credentials.valid:
        return None

    return credentials


def google_workspace_authorized() -> bool:
    return _load_credentials() is not None


def get_google_auth_url(redirect_uri: str | None = None) -> dict[str, str]:
    redirect_uri = redirect_uri or settings.google_oauth_redirect_uri
    if not redirect_uri:
        raise ValueError(
            "Google OAuth redirect URI is not configured. "
            "Set GOOGLE_OAUTH_REDIRECT_URI in .env or call /api/google/auth from the app host."
        )

    flow = Flow.from_client_secrets_file(
        str(_client_secrets_path()),
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    if state:
        _save_flow_state(state, flow.code_verifier, redirect_uri)
    return {"auth_url": auth_url, "state": state}


def exchange_google_auth_code(code: str, state: str | None = None) -> None:
    if not state:
        raise ValueError("Google OAuth callback missing state parameter.")

    saved = _load_flow_state(state)
    if saved is None:
        raise ValueError(
            "Google OAuth flow state expired or missing. Start authorization again."
        )

    flow = Flow.from_client_secrets_file(
        str(_client_secrets_path()),
        scopes=SCOPES,
        redirect_uri=saved["redirect_uri"],
        state=state,
    )
    flow.code_verifier = saved["code_verifier"]
    flow.fetch_token(code=code)
    credentials = flow.credentials
    if not credentials or not credentials.valid:
        raise ValueError("Google OAuth failed to produce valid credentials.")
    _save_credentials(credentials)


def _get_service(name: str, version: str):
    credentials = _load_credentials()
    if credentials is None:
        raise ValueError(
            "Google Workspace is not authorized. Visit /api/google/auth to authorize."
        )
    return build(name, version, credentials=credentials)


def _format_error(exc: Exception) -> str:
    if isinstance(exc, HttpError):
        try:
            error_body = json.loads(exc.content.decode("utf-8"))
            return error_body.get("error", {}).get("message", str(exc))
        except Exception:
            return str(exc)
    return str(exc)


def _parse_values(values: str) -> list[list[Any]]:
    if not values:
        return []

    try:
        parsed = json.loads(values)
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass

    rows = [line.strip() for line in values.strip().splitlines() if line.strip()]
    parsed_rows = [row.split(",") for row in rows]
    return parsed_rows


def _parse_attendees(attendees: str) -> list[dict[str, str]]:
    if not attendees:
        return []

    if "@" in attendees and "," in attendees:
        emails = [email.strip() for email in attendees.split(",") if email.strip()]
    else:
        emails = [attendees.strip()]

    return [{"email": email} for email in emails if email]


def _render_doc_content(document: dict) -> str:
    content = []
    for element in document.get("body", {}).get("content", []):
        paragraph = element.get("paragraph")
        if not paragraph:
            continue
        for elem in paragraph.get("elements", []):
            text_run = elem.get("textRun")
            if text_run:
                content.append(text_run.get("content", ""))
    return "".join(content).strip()


@tool
def list_calendar_events(calendar_id: str = "primary", max_results: int = 10) -> str:
    """List upcoming Google Calendar events."""
    try:
        service = _get_service("calendar", "v3")
        events = (
            service.events()
            .list(
                calendarId=calendar_id,
                maxResults=max(1, min(max_results, 25)),
                singleEvents=True,
                orderBy="startTime",
                timeMin="1970-01-01T00:00:00Z",
            )
            .execute()
        )
        items = []
        for event in events.get("items", []):
            items.append(
                {
                    "id": event.get("id"),
                    "summary": event.get("summary", "(no title)"),
                    "start": event.get("start", {}).get("dateTime") or event.get("start", {}).get("date"),
                    "end": event.get("end", {}).get("dateTime") or event.get("end", {}).get("date"),
                }
            )
        return json.dumps(items, indent=2)
    except Exception as exc:
        return f"Error listing calendar events: {_format_error(exc)}"


@tool
def create_calendar_event(
    summary: str,
    start_time: str,
    end_time: str,
    description: str = "",
    attendees: str = "",
    timezone: str = "UTC",
) -> str:
    """Create a Google Calendar event. Use RFC3339 timestamps for start_time and end_time."""
    try:
        service = _get_service("calendar", "v3")
        event_body = {
            "summary": summary,
            "description": description,
            "start": {"dateTime": start_time, "timeZone": timezone},
            "end": {"dateTime": end_time, "timeZone": timezone},
        }
        parsed_attendees = _parse_attendees(attendees)
        if parsed_attendees:
            event_body["attendees"] = parsed_attendees

        event = service.events().insert(calendarId="primary", body=event_body).execute()
        return json.dumps({"id": event.get("id"), "htmlLink": event.get("htmlLink")}, indent=2)
    except Exception as exc:
        return f"Error creating calendar event: {_format_error(exc)}"


@tool
def list_google_docs(limit: int = 10) -> str:
    """List Google Docs files in the authorized account."""
    try:
        service = _get_service("drive", "v3")
        query = 'mimeType="application/vnd.google-apps.document"'
        response = (
            service.files()
            .list(q=query, pageSize=max(1, min(limit, 50)), fields="files(id,name,createdTime,modifiedTime)")
            .execute()
        )
        return json.dumps(response.get("files", []), indent=2)
    except Exception as exc:
        return f"Error listing Google Docs: {_format_error(exc)}"


@tool
def create_google_doc(title: str, content: str = "") -> str:
    """Create a Google Doc with the given title and optional content."""
    try:
        docs = _get_service("docs", "v1")
        new_doc = docs.documents().create(body={"title": title}).execute()
        document_id = new_doc.get("documentId")
        if content:
            docs.documents().batchUpdate(
                documentId=document_id,
                body={
                    "requests": [
                        {
                            "insertText": {
                                "location": {"index": 1},
                                "text": content,
                            }
                        }
                    ]
                },
            ).execute()
        return json.dumps({"documentId": document_id}, indent=2)
    except Exception as exc:
        return f"Error creating Google Doc: {_format_error(exc)}"


@tool
def read_google_doc(document_id: str) -> str:
    """Read the text content from a Google Doc by document ID."""
    try:
        docs = _get_service("docs", "v1")
        document = docs.documents().get(documentId=document_id).execute()
        return _render_doc_content(document)
    except Exception as exc:
        return f"Error reading Google Doc: {_format_error(exc)}"


@tool
def list_spreadsheets(limit: int = 10) -> str:
    """List Google Sheets files in the authorized account."""
    try:
        service = _get_service("drive", "v3")
        query = 'mimeType="application/vnd.google-apps.spreadsheet"'
        response = (
            service.files()
            .list(q=query, pageSize=max(1, min(limit, 50)), fields="files(id,name,createdTime,modifiedTime)")
            .execute()
        )
        return json.dumps(response.get("files", []), indent=2)
    except Exception as exc:
        return f"Error listing spreadsheets: {_format_error(exc)}"


@tool
def create_spreadsheet(title: str) -> str:
    """Create a Google Sheet with the given title."""
    try:
        service = _get_service("sheets", "v4")
        spreadsheet = service.spreadsheets().create(body={"properties": {"title": title}}).execute()
        return json.dumps({"spreadsheetId": spreadsheet.get("spreadsheetId")}, indent=2)
    except Exception as exc:
        return f"Error creating spreadsheet: {_format_error(exc)}"


@tool
def read_spreadsheet(spreadsheet_id: str, range: str = "Sheet1!A1:100") -> str:
    """Read values from a Google Sheet range."""
    try:
        service = _get_service("sheets", "v4")
        response = (
            service.spreadsheets()
            .values()
            .get(spreadsheetId=spreadsheet_id, range=range)
            .execute()
        )
        return json.dumps(response.get("values", []), indent=2)
    except Exception as exc:
        return f"Error reading spreadsheet: {_format_error(exc)}"


@tool
def write_spreadsheet(spreadsheet_id: str, range: str, values: str) -> str:
    """Write rows to a Google Sheet range. Values can be JSON or comma-separated text."""
    try:
        parsed_values = _parse_values(values)
        if not parsed_values:
            return "Error: values must be a JSON array of rows or comma-separated text."
        service = _get_service("sheets", "v4")
        response = (
            service.spreadsheets()
            .values()
            .update(
                spreadsheetId=spreadsheet_id,
                range=range,
                valueInputOption="RAW",
                body={"values": parsed_values},
            )
            .execute()
        )
        return json.dumps(response, indent=2)
    except Exception as exc:
        return f"Error writing spreadsheet: {_format_error(exc)}"


# ---------------------------------------------------------------------------
# Google Analytics (GA4) tools
# ---------------------------------------------------------------------------

@tool
def list_ga_properties() -> str:
    """List all Google Analytics 4 (GA4) properties accessible to the authorized account."""
    try:
        from google.analytics.admin import AnalyticsAdminServiceClient
        from google.analytics.admin_v1alpha.types import ListPropertiesRequest

        credentials = _load_credentials()
        if credentials is None:
            return "Google Workspace is not authorized. Visit /api/google/auth to authorize."

        client = AnalyticsAdminServiceClient(credentials=credentials)
        results = []
        for prop in client.list_properties(ListPropertiesRequest(filter="ancestor:accounts/-", show_deleted=False)):
            results.append({
                "name": prop.name,
                "display_name": prop.display_name,
                "property_id": prop.name.split("/")[-1],
                "time_zone": prop.time_zone,
                "currency_code": prop.currency_code,
            })
        return json.dumps(results, indent=2) if results else "No GA4 properties found."
    except Exception as exc:
        return f"Error listing GA4 properties: {_format_error(exc)}"


@tool
def get_ga_report(
    property_id: str,
    start_date: str = "30daysAgo",
    end_date: str = "today",
    metrics: str = "sessions,activeUsers,screenPageViews",
    dimensions: str = "date",
) -> str:
    """Get a Google Analytics 4 report for a property.
    
    Args:
        property_id: The GA4 property ID (digits only, e.g. '123456789').
        start_date: Start date, e.g. '30daysAgo', '7daysAgo', '2024-01-01'.
        end_date: End date, e.g. 'today', '2024-12-31'.
        metrics: Comma-separated metrics e.g. 'sessions,activeUsers,screenPageViews,bounceRate'.
        dimensions: Comma-separated dimensions e.g. 'date,country,deviceCategory,pagePath'.
    """
    try:
        from google.analytics.data_v1beta import BetaAnalyticsDataClient
        from google.analytics.data_v1beta.types import (
            DateRange,
            Dimension,
            Metric,
            RunReportRequest,
        )

        credentials = _load_credentials()
        if credentials is None:
            return "Google Workspace is not authorized. Visit /api/google/auth to authorize."

        client = BetaAnalyticsDataClient(credentials=credentials)
        metric_list = [Metric(name=m.strip()) for m in metrics.split(",") if m.strip()]
        dimension_list = [Dimension(name=d.strip()) for d in dimensions.split(",") if d.strip()]

        request = RunReportRequest(
            property=f"properties/{property_id}",
            metrics=metric_list,
            dimensions=dimension_list,
            date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
        )
        response = client.run_report(request)

        dim_headers = [h.name for h in response.dimension_headers]
        met_headers = [h.name for h in response.metric_headers]
        rows = []
        for row in response.rows:
            record = {}
            for i, val in enumerate(row.dimension_values):
                record[dim_headers[i]] = val.value
            for i, val in enumerate(row.metric_values):
                record[met_headers[i]] = val.value
            rows.append(record)

        return json.dumps({"row_count": response.row_count, "rows": rows}, indent=2)
    except Exception as exc:
        return f"Error fetching GA4 report: {_format_error(exc)}"


@tool
def get_ga_realtime(property_id: str, metrics: str = "activeUsers", dimensions: str = "country") -> str:
    """Get real-time Google Analytics 4 data for a property.
    
    Args:
        property_id: The GA4 property ID (digits only, e.g. '123456789').
        metrics: Comma-separated real-time metrics e.g. 'activeUsers,screenPageViews'.
        dimensions: Comma-separated dimensions e.g. 'country,city,deviceCategory'.
    """
    try:
        from google.analytics.data_v1beta import BetaAnalyticsDataClient
        from google.analytics.data_v1beta.types import (
            Dimension,
            Metric,
            RunRealtimeReportRequest,
        )

        credentials = _load_credentials()
        if credentials is None:
            return "Google Workspace is not authorized. Visit /api/google/auth to authorize."

        client = BetaAnalyticsDataClient(credentials=credentials)
        request = RunRealtimeReportRequest(
            property=f"properties/{property_id}",
            metrics=[Metric(name=m.strip()) for m in metrics.split(",") if m.strip()],
            dimensions=[Dimension(name=d.strip()) for d in dimensions.split(",") if d.strip()],
        )
        response = client.run_realtime_report(request)

        dim_headers = [h.name for h in response.dimension_headers]
        met_headers = [h.name for h in response.metric_headers]
        rows = []
        for row in response.rows:
            record = {}
            for i, val in enumerate(row.dimension_values):
                record[dim_headers[i]] = val.value
            for i, val in enumerate(row.metric_values):
                record[met_headers[i]] = val.value
            rows.append(record)

        return json.dumps({"row_count": response.row_count, "rows": rows}, indent=2)
    except Exception as exc:
        return f"Error fetching GA4 real-time report: {_format_error(exc)}"


def get_google_workspace_tools():
    return [
        list_calendar_events,
        create_calendar_event,
        list_google_docs,
        create_google_doc,
        read_google_doc,
        list_spreadsheets,
        create_spreadsheet,
        read_spreadsheet,
        write_spreadsheet,
        list_ga_properties,
        get_ga_report,
        get_ga_realtime,
    ]
