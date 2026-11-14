import json
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Profile


def parse_request_data(request):
    """Фронтенд Megano иногда шлёт JSON как строку в ключе или обычным телом"""
    if isinstance(request.data, dict) and len(request.data) == 1:
        first_key = next(iter(request.data.keys()))
        if first_key.startswith("{"):
            try:
                return json.loads(first_key)
            except json.JSONDecodeError:
                pass
    return request.data


class SignInAPIView(APIView):
    def post(self, request):
        data = parse_request_data(request)
        username = data.get("username", "").strip()
        password = data.get("password", "")

        # вход 
        user = authenticate(request, username=username, password=password)
        if not user and "@" in username:
            user_obj = User.objects.filter(email__iexact=username).first()
            if user_obj:
                user = authenticate(
                    request, username=user_obj.username, password=password
                )

        if user is not None:
            login(request, user)
            Profile.objects.get_or_create(
                user=user, defaults={"full_name": user.get_full_name() or user.username}
            )
            return Response(status=status.HTTP_200_OK)

        return Response(
            {"error": "Неверный логин или пароль"},
            status=status.HTTP_400_BAD_REQUEST,
        )


class SignUpAPIView(APIView):
    def post(self, request):
        data = parse_request_data(request)
        name = data.get("name", "").strip()
        username = data.get("username", "").strip()
        email = data.get("email", username if "@" in username else "").strip()
        password = data.get("password", "")

        if email and User.objects.filter(email__iexact=email).exists():
            return Response(
                {
                    "error": "Пользователь с указанным email существует, автотризируйтесь"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if User.objects.filter(username=username).exists():
            return Response(
                {"error": "Пользователь с таким логином уже существует"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.create_user(
            username=username or email, email=email, password=password
        )
        Profile.objects.create(user=user, full_name=name or username)
        login(request, user)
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
            "avatar": (
                {"src": profile.avatar.url, "alt": profile.full_name}
                if profile.avatar
                else None
            ),
        }

    def get(self, request):
        return Response(
            self._serialize_profile(request.user), status=status.HTTP_200_OK
        )

    def post(self, request):
        user = request.user
        profile, _ = Profile.objects.get_or_create(user=user)
        data = request.data

        full_name = data.get("fullName", "").strip()
        email = data.get("email", "").strip()
        phone = data.get("phone", "").strip()

        errors = {}
        if not full_name:
            errors["fullName"] = "Ф. И. О. обязательно для заполнения"
        if not email:
            errors["email"] = "Email обязателен для заполнения"
        elif User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists():
            errors["email"] = "Этот email уже используется другим пользователем"

        if phone:
            if (
                Profile.objects.filter(phone=phone)
                .exclude(user=user)
                .exists()
            ):
                errors["phone"] = "Этот телефон уже используется другим пользователем"

        if errors:
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)

        user.email = email
        user.save()

        profile.full_name = full_name
        profile.phone = phone if phone else None
        profile.save()

        return Response(self._serialize_profile(user), status=status.HTTP_200_OK)


class ProfilePasswordAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        current_password = request.data.get("currentPassword", "")
        new_password = request.data.get("newPassword", "")

        if not user.check_password(current_password):
            return Response(
                {"currentPassword": "Неверный текущий пароль"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(new_password) < 4:
            return Response(
                {"newPassword": "Пароль слишком короткий"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save()
        update_session_auth_hash(request, user)
        return Response(status=status.HTTP_200_OK)


class ProfileAvatarAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        avatar_file = request.FILES.get("avatar")
        if not avatar_file:
            return Response(
                {"avatar": "Файл не выбран"}, status=status.HTTP_400_BAD_REQUEST
            )

        # Проверка типа файла (только изображения)
        if not avatar_file.content_type.startswith("image/"):
            return Response(
                {"avatar": "Можно загружать только изображения"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Проверка размера: не более 2 Мб (2 * 1024 * 1024 байт)
        if avatar_file.size > 2 * 1024 * 1024:
            return Response(
                {"avatar": "Размер изображения не должен превышать 2 МБ"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        profile, _ = Profile.objects.get_or_create(user=request.user)
        profile.avatar = avatar_file
        profile.save()

        return Response(
            {"src": profile.avatar.url, "alt": profile.full_name},
            status=status.HTTP_200_OK,
        )
