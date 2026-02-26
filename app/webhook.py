from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
import json, re
from .models import Chat, Message
@csrf_exempt
def webhook(request):
    if request.method != "POST":
        return JsonResponse({"error": "Método inválido"}, status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON inválido"}, status=400)

    # 1. Identificadores (ID do Grupo ou ID do Chat Privado)
    chat_id = data.get("chatLid") or data.get("phone") or data.get("remoteJid")
    if not chat_id: return JsonResponse({"error": "Sem ID"}, status=400)

    is_group = data.get("isGroup", False)
    from_me = data.get("fromMe", False)

    # 2. Lógica de Nomes para Participantes de Grupo
    # Se for meu: 'Você'
    # Se for grupo: Pegamos o nome do participante específico (quem mandou a msg agora)
    # Se for privado: Pegamos o nome do remetente
    if from_me:
        sender_name = "Você"
    else:
        # Prioridade para o nome de quem enviou dentro do grupo
        sender_name = data.get("participantName") or data.get("senderName") or "Membro"

    # 3. Criação/Atualização do Objeto Chat (A conversa em si)
    # O chat_id do grupo é único, então o 'nome' do Chat deve ser o nome do Grupo.
    nome_do_grupo = data.get('chatName') or sender_name
    if is_group and not nome_do_grupo.startswith("[GRUPO]"):
        nome_do_grupo = f"[GRUPO] {nome_do_grupo}"

    chat, created = Chat.objects.update_or_create(
        chat_id=chat_id,
        defaults={
            "nome": nome_do_grupo,
            "foto_url": data.get("photo") or data.get("senderPhoto"),
            "is_group": is_group,
        }
    )

    # 4. Tratamento do Conteúdo (Texto e Mídia)
    message_type = "text"
    text_message = ""
    file_url = None

    if data.get("text"):
        text_message = data.get("text", {}).get("message", "") if isinstance(data.get("text"), dict) else data.get("text")
    elif data.get("image"):
        message_type, file_url, text_message = "image", data["image"].get("imageUrl"), "Imagem" # Sem o emoji
    elif data.get("audio"):
        message_type, file_url, text_message = "audio", data["audio"].get("audioUrl"), "Audio" # Sem o emoji
    elif data.get("video"):
        message_type, file_url, text_message = "video", data["video"].get("videoUrl"), "Video" # Sem o emoji

    # 5. Salva a Mensagem vinculada ao Chat e ao Nome do Participante
    # Aqui é onde o "João" ou "Maria" ficam registrados na mensagem do grupo
    msg_obj = Message.objects.create(
        chat=chat,
        sender_name=sender_name, 
        message_type=message_type,
        text=text_message,
        file_url=file_url,
        from_me=from_me,
    )

    # 6. Disparo para WebSocket (Interface do Atendente)
    payload = {
        "chat_id": chat_id,
        "message_type": message_type,
        "text": text_message,
        "file_url": file_url,
        "from_me": from_me,
        "sender_name": sender_name, # Nome do participante que o JS vai exibir
        "nome_chat": chat.nome,     # Nome do grupo para a sidebar
        "foto_url": chat.foto_url,
        "timestamp": msg_obj.created_at.strftime("%H:%M")
    }

    channel_layer = get_channel_layer()
    safe_id = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', chat_id)
    
    # Envia para a janela do grupo e para a lista lateral global
    for group_name in [f"chat_{safe_id}", "global_admin"]:
        async_to_sync(channel_layer.group_send)(
            group_name, 
            {"type": "chat_message", "message": payload}
        )

    return JsonResponse({"status": "ok"})