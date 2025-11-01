from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import upload_router, chat_router, case_info_router  # Add chat_router
from config import get_settings
from fastapi.staticfiles import StaticFiles
import os

settings = get_settings()

app = FastAPI(
    title="Lung Cancer Detection Chatbot API",
    description="Backend API for lung cancer detection chatbot with OCR and LLM integration",
    version="1.0.0"
)

if os.path.exists("media"):
    app.mount("/media", StaticFiles(directory="media"), name="media")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(upload_router)
app.include_router(chat_router)
app.include_router(case_info_router)  # Add this

@app.get("/")
async def root():
    return {
        "message": "Lung Cancer Detection Chatbot API",
        "status": "active",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": "connected"
    }
