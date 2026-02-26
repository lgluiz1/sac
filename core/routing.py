# core/routing.py
from django.urls import re_path
import app.consumers as consumers

websocket_urlpatterns = [
    # Aceita ws/chat/id_do_chat/ ou apenas ws/chat/global/
    re_path(r'ws/chat/(?P<chat_id>[^/]+)/$', consumers.ChatConsumer.as_asgi()),
    re_path(r'ws/chat/global/$', consumers.ChatConsumer.as_asgi()),
]