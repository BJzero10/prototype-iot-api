import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import Response, JSONResponse, RedirectResponse, FileResponse
from starlette.requests import Request
from starlette.staticfiles import StaticFiles
from starlette.status import HTTP_308_PERMANENT_REDIRECT
from starlette.exceptions import HTTPException as StarletteHTTPException
import time
import os
from dotenv import load_dotenv
from manager import getWsManager, SocketManager
from api import api_router
from fastapi.openapi.docs import (
    get_redoc_html,
)
from config import IS_DEV, STATIC_DIR
from my_logging import configure_logging

log = logging.getLogger(__name__)

# we configure the logging level and format
configure_logging()
load_dotenv()

WS_HOST = os.getenv('WS_HOST_IOT', 'localhost:8000')
WS_PROTOCOL = os.getenv('WS_PROTOCOL_IOT', 'ws')
APP_ROOT_PATH = os.getenv('IOT_PYTHON_APP_ROOT_PATH', '') # /iot-demo

app = FastAPI(openapi_url="")

origins = [
    "https://fortaingenieria.pe",
    "http://fortaingenieria.pe",
    "https://www.fortaingenieria.pe",
    "http://www.fortaingenieria.pe",
]
if IS_DEV:
    origins.append("http://localhost:3000")
    origins.append("http://localhost:3103")

SocketManager.main_instance = socket_manager = SocketManager(app=app, base_app=APP_ROOT_PATH, cors_allowed_origins=origins)

html = """
<!DOCTYPE html>
<html>
    <head>
        <title>Chat</title>
    </head>
    <body>
        <h1>WebSocket Chat</h1>
        <h2>Your ID: <span id="ws-id"></span></h2>
        <form action="" onsubmit="sendMessage(event)">
            <input type="text" id="messageText" autocomplete="off"/>
            <button>Send</button>
        </form>
        <ul id='messages'>
        </ul>
        <script>
            var client_id = Date.now()
            document.querySelector("#ws-id").textContent = client_id;
            var ws = new WebSocket(`"""+WS_PROTOCOL+"""://"""+WS_HOST+"""/ws/${client_id}`);
            ws.onmessage = function(event) {
                var messages = document.getElementById('messages')
                var message = document.createElement('li')
                var content = document.createTextNode(event.data)
                message.appendChild(content)
                messages.appendChild(message)
            };
            function sendMessage(event) {
                var input = document.getElementById("messageText")
                ws.send(input.value)
                input.value = ''
                event.preventDefault()
            }
        </script>
    </body>
</html>
"""

# manager = getWsManager(False)
manager = getWsManager()

# @socket_manager.on()

# @app.websocket("/ws/main")
# async def websocket_endpoint_text(websocket: WebSocket):
#     await manager.connect(websocket)
#     try:
#         while True:
#             data = await websocket.receive_json()
#     except WebSocketDisconnect:
#         manager.disconnect(websocket)

@app.websocket("/ws/text")
async def websocket_endpoint_text(websocket: WebSocket):
    await websocket.accept()
    while True:
        data = await websocket.receive_text()
        await manager.broadcast(f"Client #controlador says: {data!r} [{str(time.time())}]")


@app.websocket("/ws/binary")
async def websocket_endpoint_binary(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_bytes()
            # print(f"Client #controlador says: {data!r} [{str(time.time())}]")
            await manager.broadcast(f"Client #controlador says: {data!r} [{str(time.time())}]")
    except WebSocketDisconnect:
        await manager.broadcast(f"Client #controlador left the chat")


@app.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: int):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.send_personal_message(f"You wrote: {data}", websocket)
            await manager.socket_broadcast(websocket, f"Client #{client_id} says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"Client #{client_id} left the chat")

API_ROOT_PAHT = "/api/v1"
API_REDOC_URL_DEFAULT = "/"
API_REDOC_URL = API_REDOC_URL_DEFAULT if not APP_ROOT_PATH else None

api = FastAPI(
    title="Kedalion",
    description="Welcome to Kedalion's API documentation! Here you will able to discover all of the ways you can interact with the Kedalion API.",
    root_path=API_ROOT_PAHT,
    docs_url=None,
    openapi_url="/openapi.json",
    redoc_url=API_REDOC_URL,
    servers=[{"url": f"{APP_ROOT_PATH}{API_ROOT_PAHT}"}],
    root_path_in_servers=not APP_ROOT_PATH
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def remove_doble_headers(request:Request, call_next):
    response:'Response' = await call_next(request)
    new_headers:list[tuple[bytes, bytes]] = []
    key_headers = []
    response.raw_headers
    for (key, value) in response.raw_headers:
        if key.lower() not in key_headers or not key.lower().startswith(b"access-control-allow"):
            new_headers.append((key, value))
            key_headers.append(key.lower())
    response.raw_headers = new_headers
    return response
    
@api.middleware("http")
async def custom_middleware(request: Request, call_next):
    try:
        body = await request.body()
        response = await call_next(request)
        if response.status_code == 422:
            # print(f"Body data: -----")
            print(f"Body data: {body!r}")
        return response
    except StarletteHTTPException as e:
        if e.status_code == 422:
            body = await request.body()
            print(f"Body data: {body!r}")
        raise

frontend = FastAPI(openapi_url="")
@frontend.get(API_ROOT_PAHT)
async def redirect_to_api():
    return RedirectResponse(f"{API_ROOT_PAHT}/", status_code=HTTP_308_PERMANENT_REDIRECT)

@frontend.get('/chat', include_in_schema=False)
async def chat_ws():
    return HTMLResponse(html)

if API_REDOC_URL is None:
    async def redoc_html(req: Request) -> HTMLResponse:
        root_path = req.scope.get("root_path", "").rstrip("/")
        openapi_url = APP_ROOT_PATH + root_path + api.openapi_url
        return get_redoc_html(
            openapi_url=openapi_url, title=f"{api.title} - ReDoc"
        )

    api.add_route(API_REDOC_URL_DEFAULT, redoc_html, include_in_schema=False)

api.include_router(api_router)

app.mount("/api/v1", app=api)
app.mount("/", app=frontend)

if STATIC_DIR and os.path.isdir(STATIC_DIR):
    # @frontend.get('/', include_in_schema=False)
    # async def index_html():
    #     return FileResponse(os.path.join(STATIC_DIR, 'index.html'))
    if os.path.isfile(os.path.join(STATIC_DIR, 'index.html')):
        @frontend.middleware("http")
        async def default_page(request, call_next):
            response:'Response' = await call_next(request)
            if response.status_code == 404:
                response.status_code = 200
                return FileResponse(os.path.join(STATIC_DIR, 'index.html'))
            return response
    frontend.mount("/", StaticFiles(directory=STATIC_DIR), name="app")

# app = socket_manager.the_app