"""DRF serializers for external integrations."""

from rest_framework import serializers


class GithubAnalyzeRequestSerializer(serializers.Serializer):
    url = serializers.CharField(required=True, allow_blank=False)


class CertificateSkillsRequestSerializer(serializers.Serializer):
    texto = serializers.CharField(required=False, allow_blank=True, default="")
    textosPorCertificado = serializers.DictField(
        child=serializers.CharField(allow_blank=True),
        required=False,
    )
