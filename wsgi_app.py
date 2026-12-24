from backend.app.main import app
from a2wsgi import ASGIMiddleware

# ASGIMiddleware envuelve la app FastAPI para que funcione en PythonAnywhere
application = ASGIMiddleware(app)