from fastapi import FastAPI

from .routers import todos

# --- FastAPI Application Instance ---
app = FastAPI(
    title="Task Management API",
    description=(
        "A Todo API demonstrating project organization with layers (Schema, Model, Repository, Service, Router)."
    ),
    version="1.0.0",
    docs_url="/docs",  # Swagger UI
    redoc_url="/redoc-api-docs",  # ReDoc
)


# --- Base Endpoints (Health Check) ---
@app.get("/")
async def read_root():
    """Returns a simple welcome message for the root endpoint."""
    return {"message": "Welcome to the Organized Todo API!"}


@app.get("/health")
async def health_check():
    """Checks the current status of the API."""
    return {
        "status": "operational",
        "version": app.version,
        "message": "API is healthy and ready!",
    }


app.include_router(todos.router)
