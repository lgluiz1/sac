from django.db import models
from django.contrib.auth.models import User

class Chat(models.Model):
    chat_id = models.CharField(max_length=50, unique=True)
    nome = models.CharField(max_length=100, blank=True, null=True)
    foto_url = models.URLField(blank=True, null=True)
    telefone = models.CharField(max_length=20, blank=True, null=True)
    is_group = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.chat_id


class Message(models.Model):
    MESSAGE_TYPES = (
        ('text', 'Texto'),
        ('image', 'Imagem'),
        ('audio', 'Áudio'),
        ('video', 'Vídeo'),
        ('document', 'Documento'),
    )

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender_name = models.CharField(max_length=100)
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES, default='text')

    text = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='messages/', blank=True, null=True)
    file_url = models.URLField(blank=True, null=True)

    from_me = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)