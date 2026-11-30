from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema_field

from jogo.models import Aluno, Ranking
from ..serializers import EmptySerializer


class RankingSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="aluno.usuario.username", read_only=True)
    nome = serializers.SerializerMethodField()

    class Meta:
        model = Ranking
        fields = [
            "id",
            "username",
            "nome",
            "pontuacao_acumulada",
            "tempo_medio_geral",
        ]

    @extend_schema_field(serializers.CharField())
    def get_nome(self, obj):
        return obj.aluno.usuario.get_full_name() or obj.aluno.usuario.username


class RankingListView(ListAPIView):
    serializer_class = RankingSerializer

    def get_queryset(self):
        return (
            Ranking.objects.select_related("aluno", "aluno__usuario")
            .order_by("-pontuacao_acumulada", "tempo_medio_geral")
        )


class MinhaPosicaoView(APIView):
    serializer_class = EmptySerializer

    def get(self, request):
        aluno = get_object_or_404(Aluno, usuario=request.user)
        rankings = list(
            Ranking.objects.select_related("aluno")
            .order_by("-pontuacao_acumulada", "tempo_medio_geral")
        )
        posicao = next(
            (
                indice
                for indice, ranking in enumerate(rankings, start=1)
                if ranking.aluno_id == aluno.id
            ),
            None,
        )
        ranking = next(
            (item for item in rankings if item.aluno_id == aluno.id),
            None,
        )
        return Response({
            "posicao": posicao,
            "pontuacao_acumulada": (
                ranking.pontuacao_acumulada if ranking else aluno.pontuacao_total
            ),
            "tempo_medio_geral": (
                ranking.tempo_medio_geral if ranking else 0.0
            ),
            "participantes": len(rankings),
        })
