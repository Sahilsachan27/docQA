"""Chat serializers."""

from rest_framework import serializers


class ChatQuestionSerializer(serializers.Serializer):
    document_id = serializers.CharField()
    question = serializers.CharField(max_length=2000)


class ChatResponseSerializer(serializers.Serializer):
    answer = serializers.CharField()
    sources = serializers.ListField(required=False)
    timestamps = serializers.ListField(required=False)
