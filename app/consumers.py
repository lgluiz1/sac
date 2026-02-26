import re
import json
from channels.generic.websocket import AsyncWebsocketConsumer

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Entra no grupo específico do chat (para atualizar a conversa aberta)
        self.chat_id = self.scope['url_route']['kwargs'].get('chat_id')
        
        # Grupo Global para atualizar a lista da esquerda (Sidebar)
        self.global_group = "global_admin"
        await self.channel_layer.group_add(self.global_group, self.channel_name)

        if self.chat_id:
            safe_chat_id = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', self.chat_id)
            self.room_group_name = f"chat_{safe_chat_id}"
            await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.global_group, self.channel_name)
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    # Este método recebe o sinal do Webhook
    async def chat_message(self, event):
        # Envia os dados brutos para o JavaScript decidir o que fazer
        await self.send(text_data=json.dumps(event["message"]))

    # 🔥 O MÉTODO QUE ESTAVA FALTANDO É ESTE:
    async def send_message(self, event):
        # Esse método recebe os dados do 'group_send' e envia para o navegador via WebSocket
        await self.send(text_data=json.dumps({
            "id": event.get("id"),
            "message_type": event.get("message_type"),
            "text": event.get("text"),
            "file_url": event.get("file_url"),
            "from_me": event.get("from_me"),
            "sender_name": event.get("sender_name"),
            "chat_id": event.get("chat_id"),
            "timestamp": event.get("timestamp", "agora"),
        }))