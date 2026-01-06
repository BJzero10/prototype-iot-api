import imp
import os
import sys
from a2wsgi import ASGIMiddleware

sys.path.insert(0, os.path.dirname(__file__))

wsgi = imp.load_source('wsgi', 'ws.py')
application = ASGIMiddleware(wsgi.app)