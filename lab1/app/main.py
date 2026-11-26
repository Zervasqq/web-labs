from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

app = FastAPI(
    title="Lab 1 HTTP Server",
    description="Первый HTTP-сервер в Docker",
    version="1.0.0",
)


@app.get("/")
def root():
    return {
        "message": "HTTP-сервер запущен и работает",
        "endpoints": ["/", "/health", "/echo", "/items/{item_id}"],
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/echo")
async def echo(request: Request, name: str = Query(default="world")):
    return {
        "greeting": f"Hello, {name}!",
        "method": request.method,
        "url": str(request.url),
        "path": request.url.path,
        "query_params": dict(request.query_params),
        "headers": dict(request.headers),
    }


@app.get("/items/{item_id}")
def get_item(item_id: int):
    if item_id <= 0:
        return JSONResponse(
            status_code=400,
            content={"error": "item_id должен быть положительным числом"},
        )
    return {"item_id": item_id, "name": f"Item #{item_id}"}
