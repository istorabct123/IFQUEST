from rest_framework.generics import ListAPIView, RetrieveAPIView

from jogo.models import Disciplina
from ..serializers import DisciplinaSerializer


class DisciplinaListView(ListAPIView):
    serializer_class = DisciplinaSerializer

    def get_queryset(self):
        return Disciplina.objects.prefetch_related("questoes").order_by("nome")


class DisciplinaDetailView(RetrieveAPIView):
    queryset = Disciplina.objects.prefetch_related("questoes")
    serializer_class = DisciplinaSerializer
