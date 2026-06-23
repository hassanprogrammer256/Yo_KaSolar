
import os

from django.core.asgi import get_asgi_application
from channels.routing import URLRouter,ProtocolTypeRouter
from sockets.routing import websocket_urlpatterns

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'SolarPay.settings')

http = get_asgi_application()

application = ProtocolTypeRouter({
    "http": http,
    "websocket": URLRouter(websocket_urlpatterns)
})
