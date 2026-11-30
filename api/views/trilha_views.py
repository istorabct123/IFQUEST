from django.shortcuts import get_object_or_404
from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.response import Response

from jogo.models import Disciplina
from ..serializers import TrilhaDisciplinaSerializer


class TrilhaListView(ListAPIView):
    serializer_class = TrilhaDisciplinaSerializer

    def get_queryset(self):
        return (
            Disciplina.objects.prefetch_related("conteudos")
            .order_by("nome")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        from jogo.models import Aluno
        context["request"].aluno = get_object_or_404(
            Aluno,
            usuario=self.request.user,
        )
        return context


class TrilhaDetailView(RetrieveAPIView):
    serializer_class = TrilhaDisciplinaSerializer

    def get_queryset(self):
        return Disciplina.objects.prefetch_related("conteudos")

    def get_serializer_context(self):
        context = super().get_serializer_context()
        from jogo.models import Aluno
        context["request"].aluno = get_object_or_404(
            Aluno,
            usuario=self.request.user,
        )
        return context
