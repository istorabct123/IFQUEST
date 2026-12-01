from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from django.contrib.auth.models import User
from drf_spectacular.utils import extend_schema_field

from jogo.models import (
    Aluno,
    Conquista,
    ConquistaAluno,
    Conteudo,
    DenunciaPerfil,
    Disciplina,
    Meta,
    ProgressoConteudo,
)


class EmptySerializer(serializers.Serializer):
    pass


class ProfileSerializer(serializers.ModelSerializer):
    matricula = serializers.CharField(source="aluno.matricula", read_only=True)
    curso = serializers.CharField(source="aluno.curso")
    pontuacao_total = serializers.IntegerField(source="aluno.pontuacao_total", read_only=True)
    vidas = serializers.IntegerField(source="aluno.vidas", read_only=True)
    dias_seguidos = serializers.IntegerField(source="aluno.dias_seguidos", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "matricula",
            "curso",
            "pontuacao_total",
            "vidas",
            "dias_seguidos",
        ]
        read_only_fields = ["id", "username", "matricula"]

    def update(self, instance, validated_data):
        aluno_data = validated_data.pop("aluno", {})
        instance = super().update(instance, validated_data)
        if aluno_data:
            for field, value in aluno_data.items():
                setattr(instance.aluno, field, value)
            instance.aluno.save(update_fields=aluno_data.keys())
        return instance


class RegisterSerializer(serializers.Serializer):
    usuario = serializers.CharField(max_length=150)
    senha = serializers.CharField(write_only=True)
    confirmar_senha = serializers.CharField(write_only=True)
    matricula = serializers.CharField(max_length=20)
    curso = serializers.CharField(max_length=100, required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["senha"] != attrs["confirmar_senha"]:
            raise serializers.ValidationError({"confirmar_senha": "As senhas não conferem."})
        if User.objects.filter(username__iexact=attrs["usuario"].strip()).exists():
            raise serializers.ValidationError({"usuario": "Esse nome de usuário já está em uso."})
        if Aluno.objects.filter(matricula=attrs["matricula"].strip()).exists():
            raise serializers.ValidationError({"matricula": "Essa matrícula já está cadastrada."})
        try:
            validate_password(attrs["senha"])
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"senha": list(exc.messages)})
        return attrs

    def create(self, validated_data):
        usuario = validated_data["usuario"].strip()
        matricula = validated_data["matricula"].strip()
        with transaction.atomic():
            user = User.objects.create_user(
                username=usuario,
                password=validated_data["senha"],
            )
            Aluno.objects.create(
                usuario=user,
                matricula=matricula,
                curso=validated_data.get("curso", "").strip(),
            )
        return user


class DisciplinaSerializer(serializers.ModelSerializer):
    total_questoes = serializers.SerializerMethodField()

    class Meta:
        model = Disciplina
        fields = ["id", "nome", "descricao", "total_questoes"]

    @extend_schema_field(serializers.IntegerField())
    def get_total_questoes(self, obj):
        return obj.questoes.count()


class ProgressoConteudoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgressoConteudo
        fields = [
            "situacao",
            "aproveitamento",
            "tentativas",
            "questoes_respondidas",
            "questoes_corretas",
            "ultima_atividade",
            "data_conclusao",
        ]


class ConteudoSerializer(serializers.ModelSerializer):
    progresso = serializers.SerializerMethodField()

    class Meta:
        model = Conteudo
        fields = [
            "id",
            "titulo",
            "descricao",
            "ordem",
            "material_teorico",
            "exemplos_praticos",
            "prerequisito",
            "progresso",
        ]

    @extend_schema_field(ProgressoConteudoSerializer(allow_null=True))
    def get_progresso(self, obj):
        aluno = getattr(self.context.get("request"), "aluno", None)
        if aluno is None:
            return None
        progresso = obj.progressos.filter(aluno=aluno).first()
        return ProgressoConteudoSerializer(progresso).data if progresso else None


class TrilhaDisciplinaSerializer(DisciplinaSerializer):
    conteudos = ConteudoSerializer(many=True, read_only=True)

    class Meta(DisciplinaSerializer.Meta):
        fields = DisciplinaSerializer.Meta.fields + ["conteudos"]


class MetaSerializer(serializers.ModelSerializer):
    disciplina = DisciplinaSerializer(read_only=True)
    disciplina_id = serializers.PrimaryKeyRelatedField(
        source="disciplina",
        queryset=Disciplina.objects.all(),
        write_only=True,
    )

    class Meta:
        model = Meta
        fields = [
            "id",
            "disciplina",
            "disciplina_id",
            "nota_alvo",
            "concluida",
            "data_criacao",
        ]
        read_only_fields = ["id", "concluida", "data_criacao"]


class ConquistaAlunoSerializer(serializers.ModelSerializer):
    codigo = serializers.CharField(source="conquista.codigo", read_only=True)
    nome = serializers.CharField(source="conquista.nome", read_only=True)
    descricao = serializers.CharField(source="conquista.descricao", read_only=True)
    icone = serializers.CharField(source="conquista.icone", read_only=True)
    categoria = serializers.CharField(source="conquista.categoria", read_only=True)
    quantidade_necessaria = serializers.IntegerField(
        source="conquista.quantidade_necessaria",
        read_only=True,
    )

    class Meta:
        model = ConquistaAluno
        fields = [
            "codigo",
            "nome",
            "descricao",
            "icone",
            "categoria",
            "quantidade_necessaria",
            "progresso_atual",
            "desbloqueada",
            "data_desbloqueio",
        ]


class PrivacyPreferencesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Aluno
        fields = [
            "nome_publico",
            "perfil_publico",
            "estatisticas_publicas",
            "conquistas_publicas",
        ]


class ProfileReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = DenunciaPerfil
        fields = ["motivo", "detalhes"]
        extra_kwargs = {
            "detalhes": {"required": False, "allow_blank": True},
        }
