# AI Document Assistant frontend

React single-page application for account access, document management, and
document-grounded chat.

## Production application

From the project root, install frontend dependencies and build the static bundle:

```powershell
cd "D:\AI Assistant\frontend"
npm ci
npm run build
```

Then run the FastAPI application:

```powershell
cd "D:\AI Assistant\backend"
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The production frontend and API are served from the same origin at
`http://127.0.0.1:8000`. Vite's development server is optional; it is not
required for normal application use.
