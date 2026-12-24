from backend.app.main import app
# Adaptador ASGI para PythonAnywhere WSGI
from a2wsgi import WSGIMiddleware

application = WSGIMiddleware(app)
