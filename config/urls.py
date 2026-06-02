"""
URL configuration for SmartGreenhouse project.
"""

from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('greenhouse/', include('greenhouse.urls', namespace='greenhouse')),
    path('modes/', include('modes.urls', namespace='modes')),
    path('reports/', include('reports.urls', namespace='reports')),
    path('notifications/', include('notifications.urls', namespace='notifications')),
    path('simulator/', include('simulator.urls', namespace='simulator')),
    path('api/', include('greenhouse.api_urls', namespace='api')),
    path('', RedirectView.as_view(url='/greenhouse/', permanent=False)),
]

