from fastapi import FastAPI

from tass.app.backend.endpoints import router

app = FastAPI()
app.include_router(router)


@app.get("/ping")
def ping():
    print("PING HIT")
    return {"ok": True}
