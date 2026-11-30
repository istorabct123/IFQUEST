from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers

from jogo.models import Aluno, Disciplina, RespostaAluno, SessaoJogo
from ..serializers import EmptySerializer


class DesempenhoView(APIView):
    serializer_class = EmptySerializer

    def get(self, request):
        aluno = get_object_or_404(Aluno, usuario=request.user)
        aluno.atualizar_vidas()
        respostas = RespostaAluno.objects.filter(sessao__aluno=aluno)
        sessoes = (
            SessaoJogo.objects.filter(aluno=aluno)
            .select_related("disciplina")
            .order_by("-data_inicio")
        )

        total = respostas.count()
        acertos = respostas.filter(correta=True).count()
        por_disciplina = []
        for disciplina in Disciplina.objects.order_by("nome"):
            respostas_disciplina = respostas.filter(
                sessao__disciplina=disciplina,
            )
            total_disciplina = respostas_disciplina.count()
            acertos_disciplina = respostas_disciplina.filter(
                correta=True,
            ).count()
            por_disciplina.append({
                "disciplina_id": disciplina.id,
                "nome": disciplina.nome,
                "total": total_disciplina,
                "acertos": acertos_disciplina,
                "aproveitamento": (
                    round(acertos_disciplina * 100 / total_disciplina, 1)
                    if total_disciplina else 0
                ),
            })

        historico = [
            {
                "id": sessao.id,
                "disciplina": sessao.disciplina.nome,
                "data_inicio": sessao.data_inicio,
                "data_fim": sessao.data_fim,
                "pontuacao": sessao.pontuacao,
                "nota": sessao.nota,
                "tempo_medio_resposta": sessao.tempo_medio_resposta,
            }
            for sessao in sessoes[:20]
        ]
        return Response({
            "pontuacao_total": aluno.pontuacao_total,
            "vidas": aluno.vidas,
            "dias_seguidos": aluno.streak_atual,
            "questoes_respondidas": total,
            "questoes_corretas": acertos,
            "aproveitamento": (
                round(acertos * 100 / total, 1) if total else 0
            ),
            "por_disciplina": por_disciplina,
            "historico": historico,
        })
