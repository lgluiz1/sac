from django.shortcuts import render

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Chat, Message
import requests
from django.conf import settings
from django.shortcuts import render, get_object_or_404
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import re
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages

@login_required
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



@login_required
def enviar(request, chat_id):
    if request.method != "POST":
        return JsonResponse({"error": "Método inválido"}, status=400)

    texto = request.POST.get("mensagem")
    if not texto:
        return JsonResponse({"error": "Mensagem vazia"}, status=400)
    # print post recebido
    print(texto)
    usuario = request.user
    chat = get_object_or_404(Chat, chat_id=chat_id)
    
    # 1. LÓGICA DE DESTINATÁRIO (Z-API)
    # Se for grupo, removemos o sufixo '-group' e garantimos o '@g.us'
    if "-group" in chat.chat_id:
        # Ex: "12345-group" -> "12345@g.us"
        whatsapp_destination = chat.chat_id.replace("-group", "@g.us")
    elif "@g.us" in chat.chat_id:
        # Se já estiver com o sufixo de grupo da API, mantemos
        whatsapp_destination = chat.chat_id
    else:
        # Para usuários normais, limpamos tudo que não é número
        # Proteção: usa chat.telefone, se não existir usa chat.chat_id
        val_para_limpar = chat.telefone if chat.telefone else chat.chat_id
        whatsapp_destination = re.sub(r'\D', '', str(val_para_limpar))

    # 2. MENSAGEM COM IDENTIFICAÇÃO (OPCIONAL)
    # Adiciona o nome do atendente antes do texto (útil em grupos)
    mensagem_final = f"{usuario.first_name}: {texto}" if usuario.first_name else texto

    # 3. CHAMADA PARA Z-API
    envio_sucesso = False
    try:
        # Verifique se a URL e o Token estão corretos conforme sua conta
        url = "https://api.z-api.io/instances/3EF4824B03D99103CCBF4ECBA99EF0FC/token/C9BF45320B2BF85B119367A9/send-text"
        payload = {
            "phone": whatsapp_destination, 
            "message": mensagem_final
        }
        headers = {
            "client-token": "Fb2392d617d3b458fb46b835af9f34304S",
            "Content-Type": "application/json"
        }

        print(f"DEBUG: Enviando para -> {whatsapp_destination}")
        
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        
        if response.status_code in [200, 201]:
            envio_sucesso = True
            print(f"Z-API SUCESSO: {response.json()}")
        else:
            print(f"Z-API ERRO ({response.status_code}): {response.text}")
            
    except Exception as e:
        print(f"ERRO CRÍTICO NA CHAMADA Z-API: {e}")

    # 4. SALVAR MENSAGEM NO BANCO
    nova_msg = Message.objects.create(
        chat=chat,
        sender_name=usuario.first_name or "Atendente",
        message_type="text",
        text=texto, # Salvamos apenas o texto digitado
        from_me=True,
    )

    # 5. DISPARAR WEBSOCKET PARA ATUALIZAR A TELA
    # Garante que o ID da sala seja o mesmo usado no consumers.py
    safe_chat_id = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', chat.chat_id)
    room_group_name = f"chat_{safe_chat_id}"
    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        room_group_name,
        {
            "type": "send_message", # Nome da função no consumers.py
            "id": nova_msg.id,
            "message_type": "text",
            "text": texto,
            "from_me": True,
            "sender_name": usuario.first_name or "Atendente",
            "chat_id": chat.chat_id,
            "timestamp": "agora"
        }
    )

    return JsonResponse({"status": "ok", "enviado": envio_sucesso})

from django.shortcuts import render

@login_required
def chat_view(request, chat_id):
    chat = get_object_or_404(Chat, chat_id=chat_id)
    mensagens = chat.messages.all().order_by("created_at")

    chats = Chat.objects.all().order_by("-updated_at")

    return render(request, "chat.html", {
        "chat": chat,
        "mensagens": mensagens,
        "chats": chats
    })

def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("/")  # ou redirecionar para o chat
        else:
            messages.error(request, "Usuário ou senha inválidos")

    return render(request, "login.html")

def logout_view(request):
    logout(request)
    return redirect("/login/")