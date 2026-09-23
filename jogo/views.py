import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum

from .models import Aluno, Disciplina, Questao, SessaoJogo, RespostaAluno, Meta, Ranking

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
    prioritarias = aluno.disciplinas_prioritarias()
    context = {
        'aluno': aluno,
        'disciplinas_prioritarias': prioritarias,
    }
    return render(request, 'jogo/inicio.html', context)


@login_required
def tabuleiro(request):
    disciplinas = Disciplina.objects.all()
    return render(request, 'jogo/tabuleiro.html', {'disciplinas': disciplinas})


@login_required
def quiz(request, disciplina_id):
    disciplina = get_object_or_404(Disciplina, id=disciplina_id)
    aluno = get_object_or_404(Aluno, usuario=request.user)

    # cria (ou reaproveita) a sessão em andamento
    sessao, criada = SessaoJogo.objects.get_or_create(
        aluno=aluno,
        disciplina=disciplina,
        data_fim__isnull=True,
        defaults={'pontuacao': 0}
    )

    # pega uma questão que o aluno ainda não respondeu nesta sessão
    respondidas_ids = sessao.respostas.values_list('questao_id', flat=True)
    questao = Questao.objects.filter(disciplina=disciplina).exclude(id__in=respondidas_ids).first()

    if not questao:
        return redirect('jogo:resultado', sessao_id=sessao.id)

    # guarda o horário em que a questão foi exibida (pra calcular tempo de resposta)
    request.session[f'inicio_questao_{questao.id}'] = time.time()
    request.session['sessao_id'] = sessao.id

    return render(request, 'jogo/quiz.html', {'questao': questao, 'sessao': sessao})


@login_required
def responder(request, questao_id):
    if request.method != 'POST':
        return redirect('jogo:tabuleiro')

    questao = get_object_or_404(Questao, id=questao_id)
    sessao_id = request.session.get('sessao_id')
    sessao = get_object_or_404(SessaoJogo, id=sessao_id)

    resposta_escolhida = request.POST.get('resposta')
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

    if correta:
        pontos = {'facil': 10, 'medio': 20, 'dificil': 30}.get(questao.nivel, 10)
        sessao.pontuacao += pontos
        sessao.save()

    return render(request, 'jogo/quiz.html', {
        'questao': questao,
        'sessao': sessao,
        'feedback': True,
        'correta': correta,
        'resposta_correta': questao.resposta_correta,
    })


@login_required
def resultado(request, sessao_id):
    sessao = get_object_or_404(SessaoJogo, id=sessao_id)

    if not sessao.data_fim:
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
        total_pontos = SessaoJogo.objects.filter(aluno=aluno).aggregate(Sum('pontuacao'))['pontuacao__sum'] or 0
        ranking.pontuacao_acumulada = total_pontos
        todos_tempos = SessaoJogo.objects.filter(aluno=aluno, tempo_medio_resposta__isnull=False)
        if todos_tempos.exists():
            ranking.tempo_medio_geral = sum(s.tempo_medio_resposta for s in todos_tempos) / todos_tempos.count()
        ranking.save()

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