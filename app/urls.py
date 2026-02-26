# app/urls.py
from django.urls import path
from .views import painel, enviar, chat_view
from django.shortcuts import get_object_or_404, redirect
from .webhook import webhook
from . import views

urlpatterns = [
    path('', painel, name='painel'),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path('painel/<str:chat_id>/', painel, name='painel_chat'),
    path('enviar/<str:chat_id>/', enviar, name='enviar'),
    path('chat/<str:chat_id>/', chat_view, name='chat_view'),
    path('webhook/', webhook, name='webhook'),
]