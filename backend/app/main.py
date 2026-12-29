from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import access, accounts, analysis, development, etf, prices, snapshots

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"

app = FastAPI(title="Vermögens-Tracker")
for module in (access, accounts, snapshots, prices, analysis, development, etf):
    app.include_router(module.router)

app.middleware("http")(access.guard)

if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        file = DIST / path
        if path and file.is_file() and DIST in file.resolve().parents:
            return FileResponse(file)
        # index.html nie cachen, damit nach einem Update die neue App lädt
        return FileResponse(DIST / "index.html", headers={"Cache-Control": "no-cache"})
