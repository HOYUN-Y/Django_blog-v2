from django.contrib import admin
from .models import ChatDocument, ChatLog, ChatSession, ChatbotSetting

admin.site.register(ChatDocument)
admin.site.register(ChatSession)
admin.site.register(ChatLog)
admin.site.register(ChatbotSetting)
