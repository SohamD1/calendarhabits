from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import engine, Base
from app.api import events, habits, chat
import os
import traceback

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Chronos API", version="1.0.0")

# Add CORS middleware FIRST (order matters)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print(f"Global exception handler caught: {exc}")
    print(f"Traceback: {traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"},
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "*",
            "Access-Control-Allow-Headers": "*",
        }
    )

app.include_router(events.router)
app.include_router(habits.router)
app.include_router(chat.router)

@app.get("/")
def root():
    return {"message": "Welcome to Chronos API", "version": "1.0.0"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}