import os
import sys

# Ensure project root directory is in sys.path
project_home = os.path.dirname(os.path.abspath(__file__))
if project_home not in sys.path:
    sys.path.insert(0, project_home)

from backend import create_app

# PythonAnywhere and WSGI servers search for 'application'
application = create_app()

if __name__ == "__main__":
    application.run()
