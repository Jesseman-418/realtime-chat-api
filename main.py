from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html

from app.main import app as chat_app

# Vercel hosts the API reference, while the container runs the chat service.
# WebSocket connections and presence share a single long-running process.
app = FastAPI(
    title=chat_app.title,
    description=chat_app.description,
    docs_url=None,
    redoc_url=None,
)
app.openapi = chat_app.openapi


@app.get("/", include_in_schema=False)
@app.get("/docs", include_in_schema=False)
def api_reference():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Realtime Chat API reference",
        swagger_ui_parameters={"supportedSubmitMethods": []},
    )
