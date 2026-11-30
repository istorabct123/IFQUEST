from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers
from ..serializers import EmptySerializer

from jogo.models import (
    Aluno,
    Conquista,
    Disciplina,
    Questao,
    Ranking,
    RespostaAluno,
    SessaoJogo,
)
from jogo.achievement_service import atualizar_conquistas


def aluno_do_usuario(request):
    return get_object_or_404(Aluno, usuario=request.user)


def questao_publica(questao):
    alternativas = [
        {"letra": "a", "texto": questao.alternativa_a},
        {"letra": "b", "texto": questao.alternativa_b},
        {"letra": "c", "texto": questao.alternativa_c},
        {"letra": "d", "texto": questao.alternativa_d},
    ]
    if questao.alternativa_e:
        alternativas.append({"letra": "e", "texto": questao.alternativa_e})
    return {
        "id": questao.id,
        "enunciado": questao.enunciado,
        "alternativas": alternativas,
        "nivel": questao.nivel,
        "ano_prova": questao.ano_prova,
        "edicao_prova": questao.edicao_prova,
        "fonte": questao.fonte,
    }


class QuizIniciarView(APIView):
    serializer_class = EmptySerializer

    def post(self, request):
        aluno = aluno_do_usuario(request)
        aluno.atualizar_vidas()
        disciplina_id = request.data.get("disciplina_id")
        disciplina = get_object_or_404(Disciplina, pk=disciplina_id)
        if aluno.vidas == 0:
            return Response(
                {"detail": "Você está sem vidas. Elas serão restauradas no próximo dia."},
                status=status.HTTP_409_CONFLICT,
            )

        sessao = SessaoJogo.objects.filter(
            aluno=aluno,
            disciplina=disciplina,
            data_fim__isnull=True,
        ).first()
        if sessao is None:
            sessao = SessaoJogo.objects.create(
                aluno=aluno,
                disciplina=disciplina,
            )

        respondidas = sessao.respostas.values_list("questao_id", flat=True)
        questao = (
            Questao.objects.filter(disciplina=disciplina)
            .exclude(id__in=respondidas)
            .order_by("pk")
            .first()
        )
        return Response({
            "id": sessao.id,
            "disciplina": {"id": disciplina.id, "nome": disciplina.nome},
            "finalizada": questao is None,
            "questao": questao_publica(questao) if questao else None,
        }, status=status.HTTP_201_CREATED)


class QuizDetailView(APIView):
    serializer_class = EmptySerializer

    def get(self, request, pk):
        aluno = aluno_do_usuario(request)
        sessao = get_object_or_404(
            SessaoJogo,
            pk=pk,
            aluno=aluno,
        )
        if sessao.data_fim is not None:
            return Response({"id": sessao.id, "finalizada": True})
        respondidas = sessao.respostas.values_list("questao_id", flat=True)
        questao = (
            Questao.objects.filter(disciplina=sessao.disciplina)
            .exclude(id__in=respondidas)
            .order_by("pk")
            .first()
        )
        return Response({
            "id": sessao.id,
            "disciplina": {
                "id": sessao.disciplina.id,
                "nome": sessao.disciplina.nome,
            },
            "finalizada": questao is None,
            "questao": questao_publica(questao) if questao else None,
        })


class QuizResponderView(APIView):
    serializer_class = EmptySerializer

    @transaction.atomic
    def post(self, request, pk):
        aluno = aluno_do_usuario(request)
        sessao = get_object_or_404(
            SessaoJogo.objects.select_for_update(),
            pk=pk,
            aluno=aluno,
            data_fim__isnull=True,
        )
        questao_id = request.data.get("questao_id")
        letra = str(request.data.get("alternativa", "")).strip().lower()
        questao = get_object_or_404(
            Questao,
            pk=questao_id,
            disciplina=sessao.disciplina,
        )

        alternativas_validas = {"a", "b", "c", "d"}
        if questao.alternativa_e:
            alternativas_validas.add("e")
        if letra not in alternativas_validas:
            return Response(
                {"alternativa": "Selecione uma alternativa válida."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if sessao.respostas.filter(questao=questao).exists():
            return Response(
                {"detail": "Esta questão já foi respondida nesta sessão."},
                status=status.HTTP_409_CONFLICT,
            )

        aluno.atualizar_vidas()
        if aluno.vidas == 0:
            return Response(
                {"detail": "Você está sem vidas."},
                status=status.HTTP_409_CONFLICT,
            )

        correta = letra == questao.resposta_correta
        tempo = max(0.0, float(request.data.get("tempo_resposta", 0)))
        RespostaAluno.objects.create(
            sessao=sessao,
            questao=questao,
            resposta_escolhida=letra,
            correta=correta,
            tempo_resposta=tempo,
        )
        aluno.registrar_dia_ativo()

        if correta:
            pontos = {"facil": 10, "medio": 20, "dificil": 30}.get(
                questao.nivel,
                10,
            )
            sessao.pontuacao += pontos
            sessao.save(update_fields=["pontuacao"])
        else:
            aluno.vidas -= 1
            aluno.save(update_fields=["vidas"])

        atualizar_conquistas(aluno, [
            Conquista.Criterio.QUESTOES_RESPONDIDAS,
            Conquista.Criterio.QUESTOES_CORRETAS,
            Conquista.Criterio.DIAS_SEGUIDOS,
            Conquista.Criterio.DISCIPLINAS_ESTUDADAS,
        ])

        return Response({
            "correta": correta,
            "alternativa_correta": questao.resposta_correta,
            "vidas": aluno.vidas,
            "pontuacao_sessao": sessao.pontuacao,
        })


class QuizResultadoView(APIView):
    serializer_class = EmptySerializer

    @transaction.atomic
    def get(self, request, pk):
        aluno = aluno_do_usuario(request)
        sessao = get_object_or_404(
            SessaoJogo.objects.select_for_update(),
            pk=pk,
            aluno=aluno,
        )
        if sessao.data_fim is None:
            respostas = sessao.respostas.all()
            total = respostas.count()
            acertos = respostas.filter(correta=True).count()
            if total:
                tempos = [item.tempo_resposta for item in respostas]
                sessao.nota = round((acertos / total) * 10, 1)
                sessao.tempo_medio_resposta = round(
                    sum(tempos) / total,
                    2,
                )
            sessao.data_fim = timezone.now()
            sessao.save(update_fields=[
                "nota",
                "tempo_medio_resposta",
                "data_fim",
            ])

            aluno.pontuacao_total += sessao.pontuacao
            aluno.save(update_fields=["pontuacao_total"])

            ranking, _ = Ranking.objects.get_or_create(aluno=aluno)
            ranking.pontuacao_acumulada = aluno.pontuacao_total
            todos_tempos = SessaoJogo.objects.filter(
                aluno=aluno,
                tempo_medio_resposta__isnull=False,
            )
            if todos_tempos.exists():
                ranking.tempo_medio_geral = round(
                    sum(
                        item.tempo_medio_resposta
                        for item in todos_tempos
                        if item.tempo_medio_resposta is not None
                    ) / todos_tempos.count(),
                    2,
                )
            ranking.save()
            atualizar_conquistas(aluno, [
                Conquista.Criterio.QUIZZES_PERFEITOS,
                Conquista.Criterio.APROVEITAMENTO_DISCIPLINA,
            ])

        respostas = sessao.respostas.all()
        total = respostas.count()
        acertos = respostas.filter(correta=True).count()
        return Response({
            "id": sessao.id,
            "disciplina": {
                "id": sessao.disciplina.id,
                "nome": sessao.disciplina.nome,
            },
            "acertos": acertos,
            "erros": total - acertos,
            "total": total,
            "aproveitamento": round(acertos * 100 / total, 1) if total else 0,
            "nota": sessao.nota,
            "pontuacao": sessao.pontuacao,
            "tempo_medio_resposta": sessao.tempo_medio_resposta,
        })
