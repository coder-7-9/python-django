from django.urls import path
from .views import CatalogAPIView

urlpatterns = [
    path('catalog/', CatalogAPIView.as_view(), name='catalog'),
]
