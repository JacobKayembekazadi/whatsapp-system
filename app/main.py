"""FastAPI application entry point"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import campaigns, webhooks
from app.config import get_settings

# Get settings
settings = get_settings()

# Create FastAPI app
app = FastAPI(
    title="WhatsApp Outbound System",
    description="FastAPI-based WhatsApp outbound messaging system with Google AI SDK",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Application startup event"""
    print(f"Starting WhatsApp Outbound System in {settings.environment} mode")
    print(f"Server running on {settings.host}:{settings.port}")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event"""
    print("Shutting down WhatsApp Outbound System")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "WhatsApp Outbound System API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "environment": settings.environment
    }


# Routers
app.include_router(campaigns.router)
app.include_router(webhooks.router)

