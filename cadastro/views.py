from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages

from jogo.models import Aluno


def index(request):
    if request.method == 'POST':
        usuario = request.POST.get('usuario')
        senha = request.POST.get('senha')
        confirmar_senha = request.POST.get('confirmar_senha')
        matricula = request.POST.get('matricula')
        curso = request.POST.get('curso')

        if senha != confirmar_senha:
            messages.error(request, 'As senhas não conferem.')
            return render(request, 'cadastro/cadastro.html')

        if User.objects.filter(username=usuario).exists():
            messages.error(request, 'Esse nome de usuário já está em uso.')
            return render(request, 'cadastro/cadastro.html')

        if Aluno.objects.filter(matricula=matricula).exists():
            messages.error(request, 'Essa matrícula já está cadastrada.')
            return render(request, 'cadastro/cadastro.html')

        novo_usuario = User.objects.create_user(username=usuario, password=senha)
        Aluno.objects.create(usuario=novo_usuario, matricula=matricula, curso=curso)

        messages.success(request, 'Cadastro realizado com sucesso! Faça login.')
        return redirect('jogo:login')

    return render(request, 'cadastro/cadastro.html')
