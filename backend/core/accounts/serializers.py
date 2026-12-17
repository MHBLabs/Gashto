import re
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.validators import validate_email
from django.utils import timezone
from rest_framework import serializers
from common.images import sanitize
from .models import Profile


class EmptyBody(serializers.Serializer):
    pass


class CsrfResponse(serializers.Serializer):
    csrfToken = serializers.CharField(read_only=True)


class Destination(serializers.Serializer):
    destination = serializers.CharField(max_length=254)

    def validate_destination(self, value):
        if "@" in value:
            validate_email(value)
            return value.casefold()
        phone = re.sub(r"[ ()-]", "", value)
        phone = "".join(str(int(c)) if c.isdecimal() else c for c in phone)
        if re.fullmatch(r"09[0-9]{9}", phone):
            phone = "+98" + phone[1:]
        if not re.fullmatch(r"\+[1-9][0-9]{7,14}", phone):
            raise serializers.ValidationError("ایمیل یا تلفن همراه معتبر وارد کنید.")
        return phone


class Registration(Destination):
    username = serializers.CharField(max_length=150, validators=User._meta.get_field("username").validators)
    password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)
    password2 = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError("تکرار رمز صحیح نیست.")
        validate_password(attrs["password"], User(username=attrs["username"], email=attrs["destination"]))
        return attrs


class OTPRequest(Destination):
    purpose = serializers.ChoiceField(choices=["login", "recover", "contact", "register"])


class Verify(OTPRequest):
    code = serializers.RegexField(r"^[0-9]{6}$", write_only=True)
    new_password = serializers.CharField(required=False, max_length=256, trim_whitespace=False, write_only=True)
    current_password = serializers.CharField(required=False, max_length=256, trim_whitespace=False, write_only=True)


class Login(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)


class PasswordChange(serializers.Serializer):
    old_password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)
    new_password = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)
    new_password2 = serializers.CharField(max_length=256, trim_whitespace=False, write_only=True)


class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    is_staff = serializers.BooleanField(source="user.is_staff", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    first_name = serializers.CharField(source="user.first_name", max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(source="user.last_name", max_length=150, required=False, allow_blank=True)
    date_joined = serializers.DateTimeField(source="user.date_joined", read_only=True)
    avatar = serializers.FileField(required=False, allow_null=True, write_only=True)

    class Meta:
        model = Profile
        fields = ["id", "user_id", "username", "email", "first_name", "last_name", "bio", "phone_number",
                  "birth_date", "avatar", "city", "created_at", "updated_at", "date_joined", "is_staff"]
        read_only_fields = ["phone_number", "user_id"]

    def validate_avatar(self, image):
        return sanitize(image) if image else None

    def validate_birth_date(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("تاریخ تولد در آینده است.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["avatar"] = f"/api/media/avatar/{instance.pk}/" if instance.avatar else None
        return data

    def update(self, instance, validated_data):
        user_fields = validated_data.pop("user", {})
        if user_fields:
            User.objects.filter(pk=instance.user_id).update(**user_fields)
            instance.user.refresh_from_db()
        return super().update(instance, validated_data)
