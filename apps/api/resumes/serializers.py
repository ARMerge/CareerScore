"""DRF serializers for stateless ATS & optimized resume endpoints."""

from rest_framework import serializers


class AtsRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)
    textoCurriculo = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)
    motivoTextoIndisponivel = serializers.ChoiceField(
        choices=["sem_arquivo", "formato_nao_suportado", "documento_sem_texto", "falha_na_leitura"],
        required=False,
        allow_null=True,
        default=None,
    )


class CurriculoGerarRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)
    contextoExterno = serializers.DictField(required=False, allow_null=True, default=None)


class CurriculoValidarRequestSerializer(serializers.Serializer):
    curriculo = serializers.DictField(required=True)


class CurriculoCompararRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)
    curriculoOtimizado = serializers.DictField(required=True)
    atsOriginal = serializers.DictField(required=False, allow_null=True, default=None)
