from rest_framework.generics import ListAPIView
from rest_framework import serializers
from drf_spectacular.utils import extend_schema_field

from jogo.models import Questao


class QuestaoPublicaSerializer(serializers.ModelSerializer):
    alternativas = serializers.SerializerMethodField()

    class Meta:
        model = Questao
        fields = [
            "id",
            "disciplina",
            "enunciado",
            "alternativas",
            "nivel",
            "ano_prova",
            "edicao_prova",
            "fonte",
            "conteudo",
        ]

    @extend_schema_field(
        serializers.ListField(
            child=serializers.DictField(),
        )
    )
    def get_alternativas(self, obj):
        alternativas = [
            {"letra": "a", "texto": obj.alternativa_a},
            {"letra": "b", "texto": obj.alternativa_b},
            {"letra": "c", "texto": obj.alternativa_c},
            {"letra": "d", "texto": obj.alternativa_d},
        ]
        if obj.alternativa_e:
            alternativas.append({"letra": "e", "texto": obj.alternativa_e})
        return alternativas


class QuestaoListView(ListAPIView):
    serializer_class = QuestaoPublicaSerializer

    def get_queryset(self):
        queryset = Questao.objects.select_related("disciplina", "conteudo")
        disciplina = self.request.query_params.get("disciplina")
        if disciplina:
            queryset = queryset.filter(disciplina_id=disciplina)
        return queryset.order_by("pk")
