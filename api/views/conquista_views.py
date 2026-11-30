from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers

from jogo.models import Aluno, Conquista, ConquistaAluno
from ..serializers import EmptySerializer


class ConquistaListView(APIView):
    serializer_class = EmptySerializer

    def get(self, request):
        aluno = get_object_or_404(Aluno, usuario=request.user)
        catalogo = Conquista.objects.filter(ativa=True).prefetch_related(
            "alunos",
        ).order_by("categoria", "nome")
        dados = []
        for conquista in catalogo:
            progresso = ConquistaAluno.objects.filter(
                aluno=aluno,
                conquista=conquista,
            ).first()
            dados.append({
                "codigo": conquista.codigo,
                "nome": conquista.nome,
                "descricao": conquista.descricao,
                "icone": conquista.icone,
                "categoria": conquista.categoria,
                "quantidade_necessaria": conquista.quantidade_necessaria,
                "pontos_recompensa": conquista.pontos_recompensa,
                "progresso_atual": (
                    progresso.progresso_atual if progresso else 0
                ),
                "desbloqueada": (
                    progresso.desbloqueada if progresso else False
                ),
                "data_desbloqueio": (
                    progresso.data_desbloqueio if progresso else None
                ),
            })
        return Response(dados)
