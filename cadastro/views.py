from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import IntegrityError, transaction

from jogo.models import Aluno


def index(request):
    if request.method == 'POST':
        usuario = (request.POST.get('usuario') or '').strip()
        senha = request.POST.get('senha') or ''
        confirmar_senha = request.POST.get('confirmar_senha') or ''
        matricula = (request.POST.get('matricula') or '').strip()
        curso = (request.POST.get('curso') or '').strip()

        if not usuario or not matricula or not senha:
            messages.error(request, 'Preencha usuário, matrícula e senha.')
            return render(request, 'cadastro/cadastro.html')

        if senha != confirmar_senha:
            messages.error(request, 'As senhas não conferem.')
            return render(request, 'cadastro/cadastro.html')

        if User.objects.filter(username__iexact=usuario).exists():
            messages.error(request, 'Esse nome de usuário já está em uso.')
            return render(request, 'cadastro/cadastro.html')

        if Aluno.objects.filter(matricula=matricula).exists():
            messages.error(request, 'Essa matrícula já está cadastrada.')
            return render(request, 'cadastro/cadastro.html')

        try:
            with transaction.atomic():
                novo_usuario = User.objects.create_user(username=usuario, password=senha)
                Aluno.objects.create(usuario=novo_usuario, matricula=matricula, curso=curso)
        except IntegrityError:
            if User.objects.filter(username__iexact=usuario).exists():
                messages.error(request, 'Esse nome de usuário já está em uso.')
            elif Aluno.objects.filter(matricula=matricula).exists():
                messages.error(request, 'Essa matrícula já está cadastrada.')
            else:
                raise
            return render(request, 'cadastro/cadastro.html')

        messages.success(request, 'Cadastro realizado com sucesso! Faça login.')
        return redirect('jogo:login')

    return render(request, 'cadastro/cadastro.html')
