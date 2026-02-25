import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Chat, Message
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync


@csrf_exempt
def webhook(request):
    if request.method != "POST":
        return JsonResponse({"error": "Método inválido"}, status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON inválido"}, status=400)

    print("Webhook recebido:", data)

    chat_id = data.get("chatLid")
    if not chat_id:
        return JsonResponse({"error": "chatLid não encontrado"}, status=400)

    nome = data.get("senderName")
    telefone = data.get("phone")
    foto = data.get("photo")
    is_group = data.get("isGroup", False)
    from_me = data.get("fromMe", False)

    chat, created = Chat.objects.get_or_create(
        chat_id=chat_id,
        defaults={
            "nome": nome,
            "foto_url": foto,
            "telefone": telefone,
            "is_group": is_group,
        }
    )

    if not created:
        chat.nome = nome or chat.nome
        chat.foto_url = foto or chat.foto_url
        chat.telefone = telefone or chat.telefone
        chat.is_group = is_group
        chat.save()

    # 🔥 DETECTAR TIPO
    message_type = "text"
    text_message = None
    file_url = None

    if data.get("text"):
        message_type = "text"
        text_message = data.get("text", {}).get("message")

    elif data.get("image"):
        message_type = "image"
        file_url = data.get("image", {}).get("imageUrl")

    elif data.get("audio"):
        message_type = "audio"
        file_url = data.get("audio", {}).get("audioUrl")

    elif data.get("video"):
        message_type = "video"
        file_url = data.get("video", {}).get("videoUrl")

    elif data.get("document"):
        message_type = "document"
        file_url = data.get("document", {}).get("documentUrl")

    # 🔥 SALVA NO BANCO
    message = Message.objects.create(
        chat=chat,
        sender_name=nome,
        message_type=message_type,
        text=text_message,
        file_url=file_url,
        from_me=from_me,
    )

    # 🔥 DISPARA WEBSOCKET
    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        f"chat_{chat_id}",
        {
            "type": "send_message",
            "id": message.id,
            "message_type": message_type,
            "text": text_message,
            "file_url": file_url,
            "from_me": from_me,
        }
    )

    return JsonResponse({"status": "ok"})