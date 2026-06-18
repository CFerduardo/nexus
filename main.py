from fastapi import FastAPI
from app.core.config import settings
from app.routers import monitor  

app = FastAPI(title=settings.PROJECT_NAME)
app.include_router(monitor.router)

@app.get("/")
async def root():
    return {"message": "Nexus Backend inicializado correctamente, cimientos firmes."}