"""
Serializers for the documents app.
"""

from rest_framework import serializers
import os

ALLOWED_EXTENSIONS = {
    "pdf": [".pdf"],
    "audio": [".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"],
    "video": [".mp4", ".mkv", ".avi", ".mov", ".webm"],
}

ALL_EXTENSIONS = []
for exts in ALLOWED_EXTENSIONS.values():
    ALL_EXTENSIONS.extend(exts)


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField()

    def validate_file(self, value):
        from django.conf import settings
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in ALL_EXTENSIONS:
            raise serializers.ValidationError(f"Unsupported file type '{ext}'.")
        max_pdf = getattr(settings, "MAX_PDF_SIZE", 50 * 1024 * 1024)
        max_media = getattr(settings, "MAX_MEDIA_SIZE", 200 * 1024 * 1024)
        if ext == ".pdf" and value.size > max_pdf:
            raise serializers.ValidationError("PDF too large.")
        elif ext != ".pdf" and value.size > max_media:
            raise serializers.ValidationError("Media file too large.")
        return value


class DocumentResponseSerializer(serializers.Serializer):
    id = serializers.CharField()
    filename = serializers.CharField()
    file_type = serializers.CharField()
    file_size = serializers.IntegerField()
    uploaded_at = serializers.DateTimeField()
    status = serializers.CharField()
    page_count = serializers.IntegerField(required=False)
    duration = serializers.FloatField(required=False)
    language = serializers.CharField(required=False)
    summary = serializers.CharField(required=False, allow_null=True)
    user_id = serializers.IntegerField()
