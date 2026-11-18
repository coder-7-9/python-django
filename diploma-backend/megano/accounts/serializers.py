"""Валидация данных API аккаунтов Megano."""
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Profile


class SignUpSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    username = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    email = serializers.EmailField(required=False, allow_blank=True, default="")
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        username = attrs.get("username", "").strip()
        email = attrs.get("email", "").strip()
        if not email and "@" in username:
            email = username
        if not email:
            raise serializers.ValidationError({"email": "Email обязателен для заполнения"})
        email = serializers.EmailField().run_validation(email)
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError({"email": "Пользователь с указанным email существует, вы можете авторизоваться"})
        effective_username = username or email
        if User.objects.filter(username=effective_username).exists():
            raise serializers.ValidationError({"username": "Пользователь с таким логином уже существует"})
        try:
            validate_password(attrs["password"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        attrs["username"] = effective_username
        attrs["email"] = email
        return attrs


class ProfileSerializer(serializers.Serializer):
    fullName = serializers.CharField(max_length=255, allow_blank=False)
    email = serializers.EmailField(allow_blank=False)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")

    def validate_email(self, value):
        user = self.context["request"].user
        if User.objects.filter(email__iexact=value).exclude(pk=user.pk).exists():
            raise serializers.ValidationError("Этот email уже используется другим пользователем")
        return value

    def validate_phone(self, value):
        user = self.context["request"].user
        if value and Profile.objects.filter(phone=value).exclude(user=user).exists():
            raise serializers.ValidationError("Этот телефон уже используется другим пользователем")
        return value


class PasswordChangeSerializer(serializers.Serializer):
    currentPassword = serializers.CharField(write_only=True, trim_whitespace=False)
    newPassword = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_currentPassword(self, value):
        if not self.context["request"].user.check_password(value):
            raise serializers.ValidationError("Неверный текущий пароль")
        return value

    def validate_newPassword(self, value):
        try:
            validate_password(value, user=self.context["request"].user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value


class AvatarUploadSerializer(serializers.Serializer):
    avatar = serializers.ImageField(required=True)

    def validate_avatar(self, value):
        if value.size > 2 * 1024 * 1024:
            raise serializers.ValidationError("Размер изображения не должен превышать 2 МБ")
        return value
