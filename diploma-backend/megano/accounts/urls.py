from django.urls import path
from .views import (
    ProfileAPIView,
    ProfileAvatarAPIView,
    ProfilePasswordAPIView,
    SignInAPIView,
    SignOutAPIView,
    SignUpAPIView,
)


urlpatterns = [
    path("sign-in", SignInAPIView.as_view(), name="sign-in"),
    path("sign-up", SignUpAPIView.as_view(), name="sign-up"),
    path("sign-out", SignOutAPIView.as_view(), name="sign-out"),
    path("profile", ProfileAPIView.as_view(), name="profile"),
    path("profile/password", ProfilePasswordAPIView.as_view(), name="profile-password"),
    path("profile/avatar", ProfileAvatarAPIView.as_view(), name="profile-avatar"),
]
