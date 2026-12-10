from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Market Research & GTM Agent")


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(
        content="""
        <!doctype html>
        <html lang="en">
          <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <title>Market Research &amp; GTM Agent</title>
          </head>
          <body style="font-family:system-ui;max-width:720px;margin:64px auto;padding:0 24px">
            <h1>Market Research &amp; GTM Agent</h1>
            <p>API status: ready</p>
            <p>For the full interface, run locally:</p>
            <pre>uv run streamlit run streamlit_app.py</pre>
          </body>
        </html>
        """
    )


@app.get("/api/status")
def status() -> dict:
    return {"status": "ready"}
