from django.shortcuts import render

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Chat, Message
import requests
from django.conf import settings
from django.shortcuts import render, get_object_or_404


#@login_required
def painel(request, chat_id=None):
    chats = Chat.objects.all().order_by("-updated_at")

    chat = None
    mensagens = None

    if chat_id:
        chat = get_object_or_404(Chat, chat_id=chat_id)
        mensagens = chat.messages.all().order_by("created_at")

    return render(request, "chat.html", {
        "chats": chats,
        "chat": chat,
        "mensagens": mensagens
    })




def enviar(request, chat_id):
    if request.method == "POST":
        texto = request.POST.get("mensagem")

        if not texto:
            return redirect("/")

        usuario = request.user
        chat = get_object_or_404(Chat, chat_id=chat_id)

        mensagem = f"{usuario.first_name}: {texto}"

        url = "https://api.z-api.io/instances/3EF4824B03D99103CCBF4ECBA99EF0FC/token/678813F69532A1386A6295A0/send-text"

        payload = {
            "phone": chat.chat_id,  # 🔥 usa chat_id correto
            "message": mensagem
        }

        requests.post(url, json=payload)

        Message.objects.create(
            chat=chat,
            sender_name=usuario.first_name,
            message_type="text",
            text=mensagem,
            from_me=True,
        )

    return redirect(f"/chat/{chat_id}/")

from django.shortcuts import render

def chat_view(request, chat_id):
    chat = get_object_or_404(Chat, chat_id=chat_id)
    mensagens = chat.messages.all().order_by("created_at")

    chats = Chat.objects.all().order_by("-updated_at")

    return render(request, "chat.html", {
        "chat": chat,
        "mensagens": mensagens,
        "chats": chats
    })