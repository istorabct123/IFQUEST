from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone

from .models import (
    Aluno,
    Conquista,
    ConquistaAluno,
    ProgressoConteudo,
    Ranking,
    RespostaAluno,
    SessaoJogo,
)


def _metricas_aluno(aluno, criterios):
    metricas = {}
    metricas_de_questoes = {
        Conquista.Criterio.QUESTOES_RESPONDIDAS,
        Conquista.Criterio.QUESTOES_CORRETAS,
        Conquista.Criterio.APROVEITAMENTO_DISCIPLINA,
        Conquista.Criterio.DISCIPLINAS_ESTUDADAS,
    }

    if criterios & metricas_de_questoes:
        respostas = RespostaAluno.objects.filter(sessao__aluno=aluno)
        progressos = ProgressoConteudo.objects.filter(aluno=aluno)
        respostas_resumo = respostas.aggregate(
            total=Count("pk"),
            corretas=Count("pk", filter=Q(correta=True)),
        )
        progressos_resumo = progressos.aggregate(
            total=Sum("questoes_respondidas"),
            corretas=Sum("questoes_corretas"),
        )
        total_questoes = respostas_resumo["total"] + (progressos_resumo["total"] or 0)
        total_corretas = respostas_resumo["corretas"] + (progressos_resumo["corretas"] or 0)

        if Conquista.Criterio.QUESTOES_RESPONDIDAS in criterios:
            metricas[Conquista.Criterio.QUESTOES_RESPONDIDAS] = total_questoes
        if Conquista.Criterio.QUESTOES_CORRETAS in criterios:
            metricas[Conquista.Criterio.QUESTOES_CORRETAS] = total_corretas
        if Conquista.Criterio.DISCIPLINAS_ESTUDADAS in criterios:
            disciplinas = set(
                respostas.values_list("questao__disciplina_id", flat=True).distinct()
            )
            disciplinas.update(
                progressos.filter(questoes_respondidas__gt=0)
                .values_list("conteudo__disciplina_id", flat=True)
                .distinct()
            )
            metricas[Conquista.Criterio.DISCIPLINAS_ESTUDADAS] = len(disciplinas)
        if Conquista.Criterio.APROVEITAMENTO_DISCIPLINA in criterios:
            por_disciplina = {}
            for item in respostas.values("questao__disciplina_id").annotate(
                total=Count("pk"),
                corretas=Count("pk", filter=Q(correta=True)),
            ):
                por_disciplina[item["questao__disciplina_id"]] = [
                    item["total"],
                    item["corretas"],
                ]
            for item in progressos.values("conteudo__disciplina_id").annotate(
                total=Sum("questoes_respondidas"),
                corretas=Sum("questoes_corretas"),
            ):
                disciplina_id = item["conteudo__disciplina_id"]
                acumulado = por_disciplina.setdefault(disciplina_id, [0, 0])
                acumulado[0] += item["total"] or 0
                acumulado[1] += item["corretas"] or 0
            metricas[Conquista.Criterio.APROVEITAMENTO_DISCIPLINA] = max(
                (
                    corretas * 100 // total
                    for total, corretas in por_disciplina.values()
                    if total
                ),
                default=0,
            )

    if Conquista.Criterio.DIAS_SEGUIDOS in criterios:
        metricas[Conquista.Criterio.DIAS_SEGUIDOS] = aluno.streak_atual
    if Conquista.Criterio.CONTEUDOS_CONCLUIDOS in criterios:
        metricas[Conquista.Criterio.CONTEUDOS_CONCLUIDOS] = ProgressoConteudo.objects.filter(
            aluno=aluno,
            situacao=ProgressoConteudo.Situacao.CONCLUIDO,
        ).count()
    if Conquista.Criterio.QUIZZES_PERFEITOS in criterios:
        metricas[Conquista.Criterio.QUIZZES_PERFEITOS] = (
            SessaoJogo.objects.filter(aluno=aluno, data_fim__isnull=False)
            .annotate(
                total=Count("respostas"),
                erros=Count("respostas", filter=Q(respostas__correta=False)),
            )
            .filter(total__gt=0, erros=0)
            .count()
        )
    return metricas


@transaction.atomic
def atualizar_conquistas(aluno, criterios=None):
    aluno = Aluno.objects.select_for_update().get(pk=aluno.pk)
    conquistas = Conquista.objects.filter(ativa=True)
    if criterios is not None:
        criterios = set(criterios)
        conquistas = conquistas.filter(criterio__in=criterios)
    conquistas = list(conquistas)
    if not conquistas:
        return []

    criterios_ativos = {conquista.criterio for conquista in conquistas}
    metricas = _metricas_aluno(aluno, criterios_ativos)
    desbloqueadas = []
    pontos_recompensa = 0

    for conquista in conquistas:
        progresso, _ = ConquistaAluno.objects.get_or_create(
            aluno=aluno,
            conquista=conquista,
        )
        if progresso.desbloqueada:
            continue

        valor_atual = min(
            metricas.get(conquista.criterio, 0),
            conquista.quantidade_necessaria,
        )
        campos_atualizados = []
        if progresso.progresso_atual != valor_atual:
            progresso.progresso_atual = valor_atual
            campos_atualizados.append("progresso_atual")

        if valor_atual >= conquista.quantidade_necessaria:
            progresso.desbloqueada = True
            progresso.data_desbloqueio = timezone.now()
            campos_atualizados.extend(["desbloqueada", "data_desbloqueio"])
            desbloqueadas.append(conquista)
            pontos_recompensa += conquista.pontos_recompensa

        if campos_atualizados:
            progresso.save(update_fields=campos_atualizados)

    if pontos_recompensa:
        aluno.pontuacao_total += pontos_recompensa
        aluno.save(update_fields=["pontuacao_total"])
        ranking, _ = Ranking.objects.get_or_create(aluno=aluno)
        ranking.pontuacao_acumulada = aluno.pontuacao_total
        ranking.save(update_fields=["pontuacao_acumulada"])

    return desbloqueadas
