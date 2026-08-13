"""
WSGI config for mcq project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os
import sys
from pathlib import Path

# Vercel imports this file from the repository root. Add the outer Django
# directory so top-level apps such as ``quiz`` resolve exactly as they do when
# running ``mcq/manage.py`` locally.
DJANGO_ROOT = Path(__file__).resolve().parents[1]
if str(DJANGO_ROOT) not in sys.path:
    sys.path.insert(0, str(DJANGO_ROOT))

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mcq.settings')

application = get_wsgi_application()
