"""DRF serializers for career analysis endpoints."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from .models import CareerAnalysis


class RunAnalysisRequestSerializer(serializers.Serializer):
    candidatoId = serializers.UUIDField(required=False, allow_null=True)
    candidato = serializers.DictField(required=False)
    textoCurriculo = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)
    motivoTextoIndisponivel = serializers.ChoiceField(
        choices=["sem_arquivo", "formato_nao_suportado", "documento_sem_texto", "falha_na_leitura"],
        required=False,
        allow_null=True,
        default=None,
    )
    textosCertificados = serializers.DictField(
        child=serializers.CharField(allow_blank=True),
        required=False,
        default=dict,
    )
    contextoExterno = serializers.DictField(required=False, allow_null=True, default=None)
    consultarGithub = serializers.BooleanField(required=False, default=True)
    forcarAtualizacaoVagas = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        if not attrs.get("candidatoId") and not attrs.get("candidato"):
            raise serializers.ValidationError("Informe 'candidato' ou 'candidatoId'.")
        return attrs


class ReanalyzeRequestSerializer(serializers.Serializer):
    sugestaoId = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    textoCurriculo = serializers.CharField(required=False, allow_null=True, allow_blank=True, default=None)
    motivoTextoIndisponivel = serializers.ChoiceField(
        choices=["sem_arquivo", "formato_nao_suportado", "documento_sem_texto", "falha_na_leitura"],
        required=False,
        allow_null=True,
        default=None,
    )
    consultarGithub = serializers.BooleanField(required=False, default=True)
    forcarAtualizacaoVagas = serializers.BooleanField(required=False, default=False)


class ActionPlanToggleSerializer(serializers.Serializer):
    concluida = serializers.BooleanField(required=True)


class ScoreSimulateRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)
    scoreAtual = serializers.IntegerField(required=False, allow_null=True, default=None)
    react = serializers.BooleanField(required=False, default=False)
    evidencia = serializers.BooleanField(required=False, default=False)
    curriculo = serializers.BooleanField(required=False, default=True)
    competenciaExtra = serializers.CharField(required=False, allow_blank=True, default="")
    competenciasExtras = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    contextoExterno = serializers.DictField(required=False, allow_null=True, default=None)


class BenchmarkRequestSerializer(serializers.Serializer):
    analise = serializers.DictField(required=True)
    area = serializers.CharField(required=True)


class CareerSuggestionsRequestSerializer(serializers.Serializer):
    candidato = serializers.DictField(required=True)


class CareerAnalysisDetailSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    idAnalise = serializers.CharField(source="analysis_code", read_only=True)
    persistido = serializers.SerializerMethodField()
    candidatoId = serializers.UUIDField(source="candidate_id", read_only=True, allow_null=True)
    candidato = serializers.JSONField(source="candidate_snapshot")
    contextoExterno = serializers.JSONField(source="contexto_externo")
    atsAnalise = serializers.JSONField(source="ats_analise")
    curriculoOtimizado = serializers.SerializerMethodField()
    curriculoEditado = serializers.BooleanField(source="curriculo_editado_flag", read_only=True)
    padraoMercado = serializers.JSONField(source="padrao_mercado")
    metaVagas = serializers.JSONField(source="meta_vagas")
    sugestoesCarreira = serializers.JSONField(source="sugestoes_carreira")
    tarefasConcluidas = serializers.JSONField(source="tarefas_concluidas")
    criadoEm = serializers.DateTimeField(source="created_at", read_only=True)

    class Meta:
        model = CareerAnalysis
        fields = [
            "id",
            "idAnalise",
            "persistido",
            "candidatoId",
            "candidato",
            "analise",
            "recomendacoes",
            "contextoExterno",
            "atsAnalise",
            "curriculoOtimizado",
            "curriculoEditado",
            "padraoMercado",
            "metaVagas",
            "sugestoesCarreira",
            "tarefasConcluidas",
            "criadoEm",
        ]

    def get_persistido(self, obj: CareerAnalysis) -> bool:
        return True

    def get_curriculoOtimizado(self, obj: CareerAnalysis) -> dict[str, Any] | None:
        return obj.curriculo_editado if obj.curriculo_editado is not None else obj.curriculo_otimizado

    def to_representation(self, instance: CareerAnalysis):
        instance.curriculo_editado_flag = instance.curriculo_editado is not None
        return super().to_representation(instance)


class CareerAnalysisListSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    idAnalise = serializers.CharField(source="analysis_code", read_only=True)
    nomeCandidato = serializers.CharField(source="nome_candidato", read_only=True)
    area = serializers.CharField(source="area_nome", read_only=True)
    score = serializers.IntegerField(source="score_empregabilidade", read_only=True)
    versaoScore = serializers.CharField(source="versao_score", read_only=True)
    dataAnalise = serializers.SerializerMethodField()

    class Meta:
        model = CareerAnalysis
        fields = ["id", "idAnalise", "nomeCandidato", "area", "score", "versaoScore", "dataAnalise"]

    def get_dataAnalise(self, obj: CareerAnalysis) -> str:
        return (obj.analise or {}).get("dataAnalise") or obj.created_at.isoformat().replace("+00:00", "Z")
