"""
URL configuration for megano project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from orders.views import payment_redirect_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('payment/<int:pk>/', payment_redirect_view, name='payment-redirect'),
    path('api/', include('orders.urls')),
    path('api/', include('products.urls')),
    path('api/', include('accounts.urls')),
    path('profile', TemplateView.as_view(template_name='frontend/profile.html')),
    path('profile/', TemplateView.as_view(template_name='frontend/profile.html')),
    path('history-order', TemplateView.as_view(template_name='frontend/historyorder.html')),
    path('order-detail/<int:id>', TemplateView.as_view(template_name='frontend/oneorder.html')),
    path('', include('frontend.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
