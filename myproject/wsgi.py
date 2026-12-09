"""
WSGI config for myproject project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.1/howto/deployment/wsgi/
"""

import logging
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myproject.settings')

application = get_wsgi_application()

# Em deploys com disco efêmero (ex.: Render free tier com SQLite), garante que o
# esquema do banco seja criado automaticamente caso `migrate` não tenha rodado no build.
try:
    from django.core.management import call_command
    from django.db import connection

    tabelas = set(connection.introspection.table_names())
    if not {'django_session', 'auth_user', 'meu_app_simulacao'}.issubset(tabelas):
        call_command('migrate', interactive=False, verbosity=0)
except Exception:
    logging.getLogger(__name__).warning('Falha ao verificar/aplicar migrations no boot WSGI.', exc_info=True)
