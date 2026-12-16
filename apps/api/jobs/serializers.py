"""DRF serializers for jobs search, recommendations, and compatibility endpoints."""

from rest_framework import serializers


class VagasRecomendacoesRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)
    forcarAtualizacao = serializers.BooleanField(required=False, default=False)


class VagasCompatibilidadeRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)
    vaga = serializers.DictField(required=False)
    vagas = serializers.ListField(child=serializers.DictField(), required=False)

    def validate(self, attrs):
        if not attrs.get("vaga") and not attrs.get("vagas"):
            raise serializers.ValidationError("Informe 'vaga' ou 'vagas' para calcular a compatibilidade.")
        return attrs
