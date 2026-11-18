"""API регистрации, авторизации и профиля Megano."""
import json

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from orders.views import merge_session_basket_to_db
from .models import Profile
from .serializers import (
    AvatarUploadSerializer,
    PasswordChangeSerializer,
    ProfileSerializer,
    SignUpSerializer,
)


def parse_request_data(request):
    if isinstance(request.data, dict) and len(request.data) == 1:
        first_key = next(iter(request.data))
        if isinstance(first_key, str) and first_key.startswith("{"):
            try:
                parsed = json.loads(first_key)
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
    return request.data


def first_error(errors):
    """Плоская строка ошибки для сохранения формата старого API регистрации."""
    if isinstance(errors, dict):
        for value in errors.values():
            return first_error(value)
    if isinstance(errors, (list, tuple)):
        return first_error(errors[0]) if errors else "Некорректные данные"
    return str(errors)


def flat_field_errors(errors):
    """Сохраняем {field: 'сообщение'} для форм редактирования Megano."""
    return {key: first_error(value) for key, value in errors.items()}


class SignInAPIView(APIView):
    def post(self, request):
        data = parse_request_data(request)
        username = str(data.get("username", "")).strip()
        password = data.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is None and "@" in username:
            user_obj = User.objects.filter(email__iexact=username).first()
            if user_obj:
                user = authenticate(request, username=user_obj.username, password=password)
        if user is None:
            return Response({"error": "Неверный логин или пароль"}, status=status.HTTP_400_BAD_REQUEST)

        login(request, user)
        merge_session_basket_to_db(request, user)
        Profile.objects.get_or_create(user=user, defaults={"full_name": user.get_full_name() or user.username})
        return Response(status=status.HTTP_200_OK)


class SignUpAPIView(APIView):
    def post(self, request):
        serializer = SignUpSerializer(data=parse_request_data(request))
        if not serializer.is_valid():
            return Response({"error": first_error(serializer.errors)}, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        with transaction.atomic():
            user = User.objects.create_user(
                username=data["username"], email=data["email"], password=data["password"]
            )
            Profile.objects.create(user=user, full_name=data.get("name") or data["username"])

        login(request, user)
        merge_session_basket_to_db(request, user)
        return Response(status=status.HTTP_200_OK)


class SignOutAPIView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_200_OK)


class ProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def _serialize_profile(self, user):
        profile, _ = Profile.objects.get_or_create(
            user=user, defaults={"full_name": user.get_full_name() or user.username}
        )
        return {
            "fullName": profile.full_name,
            "email": user.email,
            "phone": profile.phone or "",
            "avatar": {"src": profile.avatar.url, "alt": profile.full_name} if profile.avatar else None,
        }

    def get(self, request):
        return Response(self._serialize_profile(request.user), status=status.HTTP_200_OK)

    def post(self, request):
        serializer = ProfileSerializer(data=parse_request_data(request), context={"request": request})
        if not serializer.is_valid():
            return Response(flat_field_errors(serializer.errors), status=status.HTTP_400_BAD_REQUEST)
        data = serializer.validated_data
        with transaction.atomic():
            user = request.user
            profile, _ = Profile.objects.get_or_create(
                user=user, defaults={"full_name": user.get_full_name() or user.username}
            )
            user.email = data["email"]
            user.save(update_fields=["email"])
            profile.full_name = data["fullName"]
            profile.phone = data.get("phone") or None
            profile.save(update_fields=["full_name", "phone"])
        return Response(self._serialize_profile(request.user), status=status.HTTP_200_OK)


class ProfilePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=parse_request_data(request), context={"request": request})
        if not serializer.is_valid():
            return Response(flat_field_errors(serializer.errors), status=status.HTTP_400_BAD_REQUEST)
        user = request.user
        user.set_password(serializer.validated_data["newPassword"])
        user.save(update_fields=["password"])
        update_session_auth_hash(request, user)
        return Response(status=status.HTTP_200_OK)


class ProfileAvatarAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AvatarUploadSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(flat_field_errors(serializer.errors), status=status.HTTP_400_BAD_REQUEST)
        profile, _ = Profile.objects.get_or_create(
            user=request.user, defaults={"full_name": request.user.get_full_name() or request.user.username}
        )
        profile.avatar = serializer.validated_data["avatar"]
        profile.save(update_fields=["avatar"])
        return Response(
            {"src": profile.avatar.url, "alt": profile.full_name},
            status=status.HTTP_200_OK,
        )
