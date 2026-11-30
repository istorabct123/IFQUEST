from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListCreateAPIView
from rest_framework.response import Response

from jogo.models import Aluno, Meta
from ..serializers import MetaSerializer


class MetaListView(ListCreateAPIView):
    serializer_class = MetaSerializer

    def get_queryset(self):
        aluno = get_object_or_404(Aluno, usuario=self.request.user)
        metas = Meta.objects.filter(aluno=aluno).select_related("disciplina")
        for meta in metas:
            meta.concluida = (
                meta.disciplina
                and aluno.media_por_disciplina(meta.disciplina) is not None
                and aluno.media_por_disciplina(meta.disciplina) >= meta.nota_alvo
            )
        return metas

    def perform_create(self, serializer):
        aluno = get_object_or_404(Aluno, usuario=self.request.user)
        serializer.save(aluno=aluno)
