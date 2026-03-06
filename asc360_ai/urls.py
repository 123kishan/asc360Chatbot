from django.contrib import admin
from django.urls import path, include

from chatbot.views import home_view

from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', home_view, name='home'),
    path('admin/', admin.site.urls),
    path('api/chat/', include('chatbot.urls')),
] + static('/', document_root=settings.BASE_DIR)
