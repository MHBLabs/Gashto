import io
import uuid
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.files.base import ContentFile
from rest_framework import serializers


def sanitize(upload):
    error = serializers.ValidationError("تصویر معتبر JPEG، PNG یا WebP با حجم حداکثر ۴ مگابایت لازم است.")
    if not upload or upload.size > 4 * 1024 * 1024:
        raise error
    try:
        upload.seek(0)
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as image:
            if max(image.size) > 5000 or image.width * image.height > 12000000 or getattr(image, "is_animated", False):
                raise error
            image.verify()
        upload.seek(0)
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as image:
            image.load()
            clean = ImageOps.exif_transpose(image).convert("RGB")
            clean.thumbnail((1920, 1920))
            clean.info.clear()
            stream = io.BytesIO()
            clean.save(stream, format="JPEG", quality=86, optimize=True)
        return ContentFile(stream.getvalue(), name=f"{uuid.uuid4().hex}.jpg")
    except (OSError, ValueError, SyntaxError, UnidentifiedImageError, Image.DecompressionBombError):
        raise error from None


class PhotosMixin(serializers.Serializer):
    photos = serializers.ListField(child=serializers.FileField(), max_length=6, required=False, write_only=True)
    clear_photos = serializers.BooleanField(required=False, write_only=True, default=False)

    def validate_photos(self, files):
        return [sanitize(file) for file in files]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["photos"] = [f"/api/media/{self.photo_kind}/{photo.pk}/" for photo in instance.photos.all()]
        return data

    def save_photos(self, instance, files, clear):
        if files or clear:
            instance.photos.all().delete()
            for image in files:
                instance.photos.create(image=image)
