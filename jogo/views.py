import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Prefetch, Q

from .models import (
    Aluno,
    Conquista,
    ConquistaAluno,
    Conteudo,
    Disciplina,
    Meta,
    ProgressoConteudo,
    Questao,
    Ranking,
    RespostaAluno,
    SessaoJogo,
)
from .achievement_service import atualizar_conquistas


def _notificar_conquistas(request, conquistas):
    for conquista in conquistas:
        mensagem = f"Conquista desbloqueada: {conquista.nome}."
        if conquista.pontos_recompensa:
            mensagem = f"{mensagem} Você ganhou {conquista.pontos_recompensa} XP."
        messages.success(request, mensagem)


def _disciplinas_com_progresso(aluno):
    disciplinas = Disciplina.objects.annotate(
        total_questoes=Count('questoes', distinct=True),
        questoes_respondidas=Count(
            'questoes__respostaaluno__questao',
            filter=Q(questoes__respostaaluno__sessao__aluno=aluno),
            distinct=True,
        ),
    ).order_by('nome')

    for disciplina in disciplinas:
        disciplina.progresso_percentual = (
            round(disciplina.questoes_respondidas * 100 / disciplina.total_questoes)
            if disciplina.total_questoes else 0
        )
    return disciplinas


def cadastro_view(request):
    if request.method == 'POST':
        usuario = request.POST.get('usuario')
        senha = request.POST.get('senha')
        matricula = request.POST.get('matricula')
        curso = request.POST.get('curso')

        if User.objects.filter(username=usuario).exists():
            messages.error(request, 'Este usuário já existe.')
            return render(request, 'jogo/cadastro.html')

        if Aluno.objects.filter(matricula=matricula).exists():
            messages.error(request, 'Esta matrícula já está cadastrada.')
            return render(request, 'jogo/cadastro.html')

        user = User.objects.create_user(
            username=usuario,
            password=senha
        )

        Aluno.objects.create(
            usuario=user,
            matricula=matricula,
            curso=curso
        )

        messages.success(request, 'Cadastro realizado com sucesso!')
        return redirect('jogo:login')

    return render(request, 'jogo/cadastro.html')

def login_view(request):
    if request.method == 'POST':
        usuario = request.POST.get('usuario')
        senha = request.POST.get('senha')
        user = authenticate(request, username=usuario, password=senha)
        if user is not None:
            login(request, user)
            return redirect('jogo:inicio')
        else:
            messages.error(request, 'Usuário ou senha inválidos.')
    return render(request, 'jogo/login.html')


def logout_view(request):
    logout(request)
    return redirect('jogo:login')


@login_required
def inicio(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    aluno.atualizar_vidas()
    prioritarias = aluno.disciplinas_prioritarias()
    missoes_concluidas = SessaoJogo.objects.filter(
        aluno=aluno,
        data_fim__isnull=False,
    ).count()
    context = {
        'aluno': aluno,
        'disciplinas_prioritarias': prioritarias,
        'disciplinas_com_progresso': _disciplinas_com_progresso(aluno)[:4],
        'missoes_concluidas': missoes_concluidas,
        'questoes_respondidas': RespostaAluno.objects.filter(sessao__aluno=aluno).count(),
    }
    return render(request, 'jogo/inicio.html', context)


@login_required
def tabuleiro(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    aluno.atualizar_vidas()
    return render(request, 'jogo/tabuleiro.html', {
        'disciplinas': _disciplinas_com_progresso(aluno),
        'aluno': aluno,
    })


@login_required
def mapa_estudos(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    disciplinas = list(Disciplina.objects.order_by("nome"))
    disciplina_filtro = request.GET.get("disciplina", "")
    ids_disciplinas = {str(disciplina.pk) for disciplina in disciplinas}
    if disciplina_filtro not in ids_disciplinas:
        disciplina_filtro = ""
    for disciplina in disciplinas:
        disciplina.selecionada = str(disciplina.pk) == disciplina_filtro

    situacao_filtro = request.GET.get("situacao", "")
    situacoes_validas = {value for value, _ in ProgressoConteudo.Situacao.choices}
    if situacao_filtro not in situacoes_validas:
        situacao_filtro = ""

    conteudos = list(
        Conteudo.objects.select_related("disciplina", "prerequisito")
        .prefetch_related(
            Prefetch(
                "progressos",
                queryset=ProgressoConteudo.objects.filter(aluno=aluno),
                to_attr="progresso_do_aluno",
            )
        )
    )
    progresso_por_conteudo = {
        conteudo.pk: conteudo.progresso_do_aluno[0]
        for conteudo in conteudos
        if conteudo.progresso_do_aluno
    }
    concluidos = {
        conteudo_id
        for conteudo_id, progresso in progresso_por_conteudo.items()
        if progresso.situacao == ProgressoConteudo.Situacao.CONCLUIDO
    }
    percentual_geral = round(len(concluidos) * 100 / len(conteudos)) if conteudos else 0

    trilhas = []
    for disciplina in disciplinas:
        conteudos_disciplina = [
            conteudo for conteudo in conteudos
            if conteudo.disciplina_id == disciplina.pk
        ]
        concluidos_disciplina = sum(
            conteudo.pk in concluidos for conteudo in conteudos_disciplina
        )
        itens = []
        if not disciplina_filtro or disciplina_filtro == str(disciplina.pk):
            for conteudo in conteudos_disciplina:
                progresso = progresso_por_conteudo.get(conteudo.pk)
                situacao = progresso.situacao if progresso else ProgressoConteudo.Situacao.PENDENTE
                if situacao_filtro and situacao != situacao_filtro:
                    continue
                itens.append({
                    "conteudo": conteudo,
                    "progresso": progresso,
                    "situacao": situacao,
                    "bloqueado": bool(
                        conteudo.prerequisito_id
                        and conteudo.prerequisito_id not in concluidos
                    ),
                    "recomendar_revisao": bool(
                        progresso
                        and progresso.tentativas
                        and progresso.aproveitamento < 80
                        and situacao != ProgressoConteudo.Situacao.CONCLUIDO
                    ),
                })

        trilhas.append({
            "disciplina": disciplina,
            "itens": itens,
            "total": len(conteudos_disciplina),
            "concluidos": concluidos_disciplina,
            "percentual": (
                round(concluidos_disciplina * 100 / len(conteudos_disciplina))
                if conteudos_disciplina else 0
            ),
        })

    if disciplina_filtro:
        trilhas = [
            trilha for trilha in trilhas
            if str(trilha["disciplina"].pk) == disciplina_filtro
        ]

    return render(request, "jogo/mapa_estudos.html", {
        "disciplinas": disciplinas,
        "trilhas": trilhas,
        "disciplina_filtro": disciplina_filtro,
        "situacao_filtro": situacao_filtro,
        "situacoes": ProgressoConteudo.Situacao.choices,
        "total_conteudos": len(conteudos),
        "total_concluidos": len(concluidos),
        "percentual_geral": percentual_geral,
    })


@login_required
def conquistas(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    categoria_filtro = request.GET.get("categoria", "")
    categorias_validas = {valor for valor, _ in Conquista.Categoria.choices}
    if categoria_filtro not in categorias_validas:
        categoria_filtro = ""

    todas_conquistas = list(
        Conquista.objects.filter(ativa=True).prefetch_related(
            Prefetch(
                "alunos",
                queryset=ConquistaAluno.objects.filter(aluno=aluno),
                to_attr="progresso_do_aluno",
            )
        )
    )
    total_desbloqueadas = 0
    conquistas_visiveis = []
    for conquista in todas_conquistas:
        progresso = (
            conquista.progresso_do_aluno[0]
            if conquista.progresso_do_aluno
            else None
        )
        conquista.progresso_atual = progresso.progresso_atual if progresso else 0
        conquista.desbloqueada = bool(progresso and progresso.desbloqueada)
        conquista.percentual_progresso = min(
            100,
            round(conquista.progresso_atual * 100 / conquista.quantidade_necessaria),
        )
        if conquista.desbloqueada:
            total_desbloqueadas += 1
        if not categoria_filtro or conquista.categoria == categoria_filtro:
            conquistas_visiveis.append(conquista)

    total = len(todas_conquistas)
    return render(request, "jogo/conquistas.html", {
        "conquistas": conquistas_visiveis,
        "categorias": Conquista.Categoria.choices,
        "categoria_filtro": categoria_filtro,
        "total_conquistas": total,
        "total_desbloqueadas": total_desbloqueadas,
        "percentual_geral": round(total_desbloqueadas * 100 / total) if total else 0,
    })


@login_required
def conteudo(request, conteudo_id):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    item = get_object_or_404(
        Conteudo.objects.select_related("disciplina", "prerequisito"),
        pk=conteudo_id,
    )

    if item.prerequisito_id:
        prerequisito_concluido = ProgressoConteudo.objects.filter(
            aluno=aluno,
            conteudo_id=item.prerequisito_id,
            situacao=ProgressoConteudo.Situacao.CONCLUIDO,
        ).exists()
        if not prerequisito_concluido:
            messages.info(request, "Conclua o conteúdo pré-requisito para liberar esta etapa.")
            return redirect("jogo:mapa_estudos")

    agora = timezone.now()
    progresso, _ = ProgressoConteudo.objects.get_or_create(
        aluno=aluno,
        conteudo=item,
        defaults={
            "situacao": ProgressoConteudo.Situacao.EM_ANDAMENTO,
            "ultima_atividade": agora,
        },
    )
    if progresso.situacao == ProgressoConteudo.Situacao.PENDENTE:
        progresso.situacao = ProgressoConteudo.Situacao.EM_ANDAMENTO
    progresso.ultima_atividade = agora
    progresso.save(update_fields=["situacao", "ultima_atividade"])

    questoes = list(item.questoes.order_by("pk"))
    resultado_pratica = None

    if request.method == "POST":
        acao = request.POST.get("acao")
        if acao not in {"praticar", "avaliar"}:
            messages.error(request, "Escolha praticar ou enviar a avaliação.")
            return redirect("jogo:conteudo", conteudo_id=item.pk)
        if not questoes:
            messages.error(request, "Este conteúdo ainda não possui questões vinculadas.")
            return redirect("jogo:conteudo", conteudo_id=item.pk)

        respostas = {}
        for questao in questoes:
            resposta = request.POST.get(f"questao_{questao.pk}")
            alternativas_validas = {"a", "b", "c", "d"}
            if questao.alternativa_e:
                alternativas_validas.add("e")
            if resposta not in alternativas_validas:
                messages.error(request, "Responda todas as questões antes de continuar.")
                return redirect("jogo:conteudo", conteudo_id=item.pk)
            respostas[questao.pk] = resposta

        acertos = sum(
            respostas[questao.pk] == questao.resposta_correta
            for questao in questoes
        )
        aproveitamento = round(acertos * 100 / len(questoes))
        progresso.questoes_respondidas += len(questoes)
        progresso.questoes_corretas += acertos
        progresso.ultima_atividade = agora
        aluno.registrar_dia_ativo()

        if acao == "praticar":
            progresso.save(update_fields=[
                "questoes_respondidas",
                "questoes_corretas",
                "ultima_atividade",
            ])
            _notificar_conquistas(
                request,
                atualizar_conquistas(aluno, [
                    Conquista.Criterio.QUESTOES_RESPONDIDAS,
                    Conquista.Criterio.QUESTOES_CORRETAS,
                    Conquista.Criterio.DIAS_SEGUIDOS,
                    Conquista.Criterio.DISCIPLINAS_ESTUDADAS,
                ]),
            )
            for questao in questoes:
                questao.resposta_pratica = respostas[questao.pk]
                questao.pratica_correta = (
                    respostas[questao.pk] == questao.resposta_correta
                )
            resultado_pratica = {
                "acertos": acertos,
                "total": len(questoes),
                "aproveitamento": aproveitamento,
            }
        else:
            ja_concluido = progresso.situacao == ProgressoConteudo.Situacao.CONCLUIDO
            progresso.tentativas += 1
            progresso.aproveitamento = max(progresso.aproveitamento, aproveitamento)
            progresso.ultima_atividade = agora
            pontos_conclusao = 0
            if aproveitamento >= 80:
                progresso.situacao = ProgressoConteudo.Situacao.CONCLUIDO
                if progresso.data_conclusao is None:
                    progresso.data_conclusao = agora
                if not ja_concluido:
                    pontos_por_nivel = {"facil": 10, "medio": 20, "dificil": 30}
                    pontos_conclusao = sum(
                        pontos_por_nivel.get(questao.nivel, 10)
                        for questao in questoes
                        if respostas[questao.pk] == questao.resposta_correta
                    )
                    aluno.pontuacao_total += pontos_conclusao
                    aluno.save(update_fields=["pontuacao_total"])
                    ranking, _ = Ranking.objects.get_or_create(aluno=aluno)
                    ranking.pontuacao_acumulada = aluno.pontuacao_total
                    ranking.save(update_fields=["pontuacao_acumulada"])
            elif progresso.situacao != ProgressoConteudo.Situacao.CONCLUIDO:
                progresso.situacao = ProgressoConteudo.Situacao.EM_ANDAMENTO
            progresso.save(update_fields=[
                "tentativas",
                "aproveitamento",
                "questoes_respondidas",
                "questoes_corretas",
                "ultima_atividade",
                "situacao",
                "data_conclusao",
            ])
            _notificar_conquistas(
                request,
                atualizar_conquistas(aluno, [
                    Conquista.Criterio.QUESTOES_RESPONDIDAS,
                    Conquista.Criterio.QUESTOES_CORRETAS,
                    Conquista.Criterio.DIAS_SEGUIDOS,
                    Conquista.Criterio.CONTEUDOS_CONCLUIDOS,
                    Conquista.Criterio.DISCIPLINAS_ESTUDADAS,
                    Conquista.Criterio.APROVEITAMENTO_DISCIPLINA,
                ]),
            )
            if aproveitamento >= 80:
                messages.success(
                    request,
                    f"Aproveitamento de {aproveitamento}%. Conteúdo concluído! Você ganhou {pontos_conclusao} XP."
                    if pontos_conclusao
                    else f"Aproveitamento de {aproveitamento}%. Conteúdo concluído!",
                )
            else:
                messages.info(
                    request,
                    f"Aproveitamento de {aproveitamento}%. Revise o material e tente novamente para atingir 80%.",
                )
            return redirect("jogo:conteudo", conteudo_id=item.pk)

    for questao in questoes:
        questao.alternativas = [
            ("a", questao.alternativa_a),
            ("b", questao.alternativa_b),
            ("c", questao.alternativa_c),
            ("d", questao.alternativa_d),
        ]
        if questao.alternativa_e:
            questao.alternativas.append(("e", questao.alternativa_e))

    return render(request, "jogo/conteudo.html", {
        "conteudo": item,
        "progresso": progresso,
        "questoes": questoes,
        "resultado_pratica": resultado_pratica,
        "recomendar_revisao": (
            progresso.tentativas > 0
            and progresso.aproveitamento < 80
            and progresso.situacao != ProgressoConteudo.Situacao.CONCLUIDO
        ),
    })


@login_required
def quiz(request, disciplina_id):
    disciplina = get_object_or_404(Disciplina, id=disciplina_id)
    aluno = get_object_or_404(Aluno, usuario=request.user)
    aluno.atualizar_vidas()

    sessao = SessaoJogo.objects.filter(
        aluno=aluno,
        disciplina=disciplina,
        data_fim__isnull=True,
    ).first()

    if sessao:
        respondidas_ids = sessao.respostas.values_list('questao_id', flat=True)
        questao = Questao.objects.filter(disciplina=disciplina).exclude(id__in=respondidas_ids).first()
        if not questao:
            return redirect('jogo:resultado', sessao_id=sessao.id)

    if aluno.vidas == 0:
        return render(request, 'jogo/quiz.html', {
            'disciplina': disciplina,
            'aluno': aluno,
            'sem_vidas': True,
        })

    if not sessao:
        sessao = SessaoJogo.objects.create(aluno=aluno, disciplina=disciplina)
        questao = Questao.objects.filter(disciplina=disciplina).first()

    if not questao:
        return redirect('jogo:resultado', sessao_id=sessao.id)

    # guarda o horário em que a questão foi exibida (pra calcular tempo de resposta)
    request.session[f'inicio_questao_{questao.id}'] = time.time()
    request.session['sessao_id'] = sessao.id

    return render(request, 'jogo/quiz.html', {
        'questao': questao,
        'sessao': sessao,
        'aluno': aluno,
    })


@login_required
def responder(request, questao_id):
    if request.method != 'POST':
        return redirect('jogo:tabuleiro')

    questao = get_object_or_404(Questao, id=questao_id)
    sessao_id = request.session.get('sessao_id')
    sessao = get_object_or_404(
        SessaoJogo,
        id=sessao_id,
        aluno__usuario=request.user,
        disciplina_id=questao.disciplina_id,
        data_fim__isnull=True,
    )
    aluno = sessao.aluno
    aluno.atualizar_vidas()

    resposta_existente = sessao.respostas.filter(questao=questao).first()
    if resposta_existente:
        return render(request, 'jogo/quiz.html', {
            'questao': questao,
            'sessao': sessao,
            'aluno': aluno,
            'feedback': True,
            'correta': resposta_existente.correta,
            'resposta_correta': questao.resposta_correta,
        })

    if aluno.vidas == 0:
        return redirect('jogo:quiz', disciplina_id=sessao.disciplina_id)

    resposta_escolhida = request.POST.get('resposta')
    alternativas_validas = {"a", "b", "c", "d"}
    if questao.alternativa_e:
        alternativas_validas.add("e")
    if resposta_escolhida not in alternativas_validas:
        messages.error(request, 'Selecione uma alternativa válida.')
        return redirect('jogo:quiz', disciplina_id=sessao.disciplina_id)

    correta = (resposta_escolhida == questao.resposta_correta)

    inicio_ts = request.session.get(f'inicio_questao_{questao.id}', time.time())
    tempo_resposta = round(time.time() - inicio_ts, 2)

    RespostaAluno.objects.create(
        sessao=sessao,
        questao=questao,
        resposta_escolhida=resposta_escolhida,
        correta=correta,
        tempo_resposta=tempo_resposta,
    )
    aluno.registrar_dia_ativo()

    if correta:
        pontos = {'facil': 10, 'medio': 20, 'dificil': 30}.get(questao.nivel, 10)
        sessao.pontuacao += pontos
        sessao.save()
    else:
        aluno.vidas -= 1
        aluno.save(update_fields=['vidas'])

    _notificar_conquistas(
        request,
        atualizar_conquistas(aluno, [
            Conquista.Criterio.QUESTOES_RESPONDIDAS,
            Conquista.Criterio.QUESTOES_CORRETAS,
            Conquista.Criterio.DIAS_SEGUIDOS,
            Conquista.Criterio.DISCIPLINAS_ESTUDADAS,
        ]),
    )

    return render(request, 'jogo/quiz.html', {
        'questao': questao,
        'sessao': sessao,
        'aluno': aluno,
        'feedback': True,
        'correta': correta,
        'resposta_correta': questao.resposta_correta,
    })


@login_required
def resultado(request, sessao_id):
    sessao = get_object_or_404(SessaoJogo, id=sessao_id)

    if sessao.data_fim is None:
        respostas = sessao.respostas.all()
        total = respostas.count()
        if total > 0:
            tempo_medio = sum(r.tempo_resposta for r in respostas) / total
            acertos = respostas.filter(correta=True).count()
            sessao.nota = round((acertos / total) * 10, 1)
            sessao.tempo_medio_resposta = round(tempo_medio, 2)
        sessao.data_fim = timezone.now()
        sessao.save()

        # atualiza pontuação total do aluno e o ranking
        aluno = sessao.aluno
        aluno.pontuacao_total += sessao.pontuacao
        aluno.save()

        ranking, _ = Ranking.objects.get_or_create(aluno=aluno)
        ranking.pontuacao_acumulada = aluno.pontuacao_total
        todos_tempos = SessaoJogo.objects.filter(aluno=aluno, tempo_medio_resposta__isnull=False)
        if todos_tempos.exists():
            ranking.tempo_medio_geral = sum(s.tempo_medio_resposta for s in todos_tempos) / todos_tempos.count()
        ranking.save()
        _notificar_conquistas(
            request,
            atualizar_conquistas(
                aluno,
                [
                    Conquista.Criterio.QUIZZES_PERFEITOS,
                    Conquista.Criterio.APROVEITAMENTO_DISCIPLINA,
                ],
            ),
        )

    return render(request, 'jogo/resultado.html', {'sessao': sessao})


@login_required
def ranking(request):
    rankings = Ranking.objects.all().order_by('-pontuacao_acumulada', 'tempo_medio_geral')
    return render(request, 'jogo/ranking.html', {'rankings': rankings})


@login_required
def desempenho(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    sessoes = SessaoJogo.objects.filter(aluno=aluno).order_by('-data_inicio')
    return render(request, 'jogo/desempenho.html', {'sessoes': sessoes, 'aluno': aluno})


@login_required
def perfil(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)
    aluno.atualizar_vidas()
    respostas = RespostaAluno.objects.filter(sessao__aluno=aluno)
    total_respostas = respostas.count()
    total_acertos = respostas.filter(correta=True).count()
    aproveitamento = round(total_acertos / total_respostas * 100, 1) if total_respostas else 0
    missoes_concluidas = SessaoJogo.objects.filter(
        aluno=aluno,
        data_fim__isnull=False,
    ).count()

    return render(request, 'jogo/perfil.html', {
        'aluno': aluno,
        'total_respostas': total_respostas,
        'total_acertos': total_acertos,
        'aproveitamento': aproveitamento,
        'missoes_concluidas': missoes_concluidas,
    })


@login_required
def metas(request):
    aluno = get_object_or_404(Aluno, usuario=request.user)

    if request.method == 'POST':
        disciplina_id = request.POST.get('disciplina')
        nota_alvo = request.POST.get('nota_alvo')
        disciplina = get_object_or_404(Disciplina, id=disciplina_id)
        Meta.objects.create(aluno=aluno, disciplina=disciplina, nota_alvo=nota_alvo)
        messages.success(request, 'Meta criada com sucesso!')
        return redirect('jogo:metas')

    metas_aluno = Meta.objects.filter(aluno=aluno)
    disciplinas = Disciplina.objects.all()
    return render(request, 'jogo/metas.html', {'metas': metas_aluno, 'disciplinas': disciplinas})