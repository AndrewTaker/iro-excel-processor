from typing import Annotated

from fastapi import FastAPI, File, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from internal.processor import Processor
from web.state import IMState

app = FastAPI()

templates = Jinja2Templates(directory="web/templates")

db = IMState()


@app.get("/", response_class=HTMLResponse)
async def homepage(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/upload_file", response_class=HTMLResponse)
async def get_upload_file(request: Request):
    processors = db.get_all()
    return templates.TemplateResponse(request, "upload_file.html", {"data": processors})


@app.post(
    "/upload_file",
    response_class=HTMLResponse,
)
async def post_upload_file(request: Request, file: Annotated[bytes, File()]):
    try:
        db.create_or_update(Processor(file))
    except Exception as e:
        return templates.TemplateResponse(
            request,
            "upload_file.html",
            {"errors": [e]},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    return RedirectResponse("/upload_file", status_code=status.HTTP_302_FOUND)
