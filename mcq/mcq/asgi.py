"""
ASGI config for mcq project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
import sys
from pathlib import Path

# Keep direct ASGI imports consistent with the WSGI/Vercel runtime path.
DJANGO_ROOT = Path(__file__).resolve().parents[1]
if str(DJANGO_ROOT) not in sys.path:
    sys.path.insert(0, str(DJANGO_ROOT))

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mcq.settings')

application = get_asgi_application()
