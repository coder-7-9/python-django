from rest_framework import serializers


class PaymentValidationSerializer(serializers.Serializer):
    account_number = serializers.CharField(max_length=8, min_length=1)

    def validate_account_number(self, value):
        # 1. Проверка, что переданы только цифры
        if not value.isdigit():
            raise serializers.ValidationError("Номер должен состоять только из цифр.")
        
        # 2. Проверка длины (дополнительно подстрахуем max_length)
        if len(value) > 8:
            raise serializers.ValidationError("Номер не должен быть длиннее 8 цифр.")
            
        # 3. Проверка на чётность числового значения
        if int(value) % 2 != 0:
            raise serializers.ValidationError("Номер должен быть чётным числом.")
            
        return value
