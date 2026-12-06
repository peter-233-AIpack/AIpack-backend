# Interview Analysis API Server

This is a FastAPI-based REST API server for the interview analysis system. It provides endpoints for user authentication, file uploads/downloads, AI agents for analysis and translation, and listing archives/results.

## Installation

1. Navigate to the backend directory:
   cd backend

2. Install dependencies:
   pip install -r requirements.txt

## Running the Server

Use the provided script:
./server/start_server.sh

Or manually:
uvicorn server.main:app --reload --host 0.0.0.0 --port 8000

## API Documentation

Once running, visit http://localhost:8000/docs for the interactive Swagger UI to explore and test endpoints.

## Endpoints

- **Auth**: /auth/register, /auth/login, /auth/me
- **Files**: /files/{scope}/upload, /files/{scope}/list, /files/{scope}/delete/{file_id}
- **Agents**: /agents/interview-analysis, /agents/paper-translate
- **Requests**: /requests
- **Archives/Results**: /archives, /results
- **Downloads**: /downloads/{type}/{id} (info)

All protected endpoints require JWT token in Authorization header: Bearer <token>