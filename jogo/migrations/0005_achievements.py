import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


def criar_conquistas_iniciais(apps, schema_editor):
    Conquista = apps.get_model("jogo", "Conquista")
    conquistas = [
        {
            "codigo": "primeiro-passo",
            "nome": "Primeiro passo",
            "descricao": "Responda à sua primeira questão.",
            "icone": "👣",
            "categoria": "estudo",
            "criterio": "questoes_respondidas",
            "quantidade_necessaria": 1,
            "pontos_recompensa": 15,
        },
        {
            "codigo": "em-chamas",
            "nome": "Em chamas",
            "descricao": "Estude por três dias consecutivos.",
            "icone": "🔥",
            "categoria": "constancia",
            "criterio": "dias_seguidos",
            "quantidade_necessaria": 3,
            "pontos_recompensa": 30,
        },
        {
            "codigo": "estudioso",
            "nome": "Estudioso",
            "descricao": "Conclua dez conteúdos da trilha.",
            "icone": "📚",
            "categoria": "estudo",
            "criterio": "conteudos_concluidos",
            "quantidade_necessaria": 10,
            "pontos_recompensa": 50,
        },
        {
            "codigo": "mente-brilhante",
            "nome": "Mente brilhante",
            "descricao": "Acerte vinte questões.",
            "icone": "💡",
            "categoria": "desempenho",
            "criterio": "questoes_corretas",
            "quantidade_necessaria": 20,
            "pontos_recompensa": 40,
        },
        {
            "codigo": "especialista",
            "nome": "Especialista",
            "descricao": "Alcance pelo menos 90% de aproveitamento em uma disciplina.",
            "icone": "🎓",
            "categoria": "desempenho",
            "criterio": "aproveitamento_disciplina",
            "quantidade_necessaria": 90,
            "pontos_recompensa": 100,
        },
        {
            "codigo": "polivalente",
            "nome": "Polivalente",
            "descricao": "Estude cinco disciplinas diferentes.",
            "icone": "🧭",
            "categoria": "exploracao",
            "criterio": "disciplinas_estudadas",
            "quantidade_necessaria": 5,
            "pontos_recompensa": 60,
        },
        {
            "codigo": "perfeccionista",
            "nome": "Perfeccionista",
            "descricao": "Conclua um quiz sem errar nenhuma questão.",
            "icone": "✨",
            "categoria": "desempenho",
            "criterio": "quizzes_perfeitos",
            "quantidade_necessaria": 1,
            "pontos_recompensa": 50,
        },
        {
            "codigo": "incansavel",
            "nome": "Incansável",
            "descricao": "Responda a cem questões.",
            "icone": "⚡",
            "categoria": "constancia",
            "criterio": "questoes_respondidas",
            "quantidade_necessaria": 100,
            "pontos_recompensa": 100,
        },
    ]
    for conquista in conquistas:
        Conquista.objects.get_or_create(
            codigo=conquista["codigo"],
            defaults=conquista,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("jogo", "0004_knowledge_trail"),
    ]

    operations = [
        migrations.AddField(
            model_name="progressoconteudo",
            name="questoes_respondidas",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="progressoconteudo",
            name="questoes_corretas",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.CreateModel(
            name="Conquista",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("codigo", models.SlugField(max_length=60, unique=True)),
                ("nome", models.CharField(max_length=100)),
                ("descricao", models.TextField()),
                ("icone", models.CharField(default="🏅", max_length=16)),
                (
                    "categoria",
                    models.CharField(
                        choices=[
                            ("estudo", "Estudo"),
                            ("constancia", "Constância"),
                            ("desempenho", "Desempenho"),
                            ("exploracao", "Exploração"),
                        ],
                        max_length=16,
                    ),
                ),
                (
                    "criterio",
                    models.CharField(
                        choices=[
                            ("questoes_respondidas", "Questões respondidas"),
                            ("questoes_corretas", "Questões corretas"),
                            ("dias_seguidos", "Dias consecutivos"),
                            ("conteudos_concluidos", "Conteúdos concluídos"),
                            ("aproveitamento_disciplina", "Aproveitamento em uma disciplina"),
                            ("disciplinas_estudadas", "Disciplinas estudadas"),
                            ("quizzes_perfeitos", "Quizzes sem erros"),
                        ],
                        max_length=32,
                    ),
                ),
                (
                    "quantidade_necessaria",
                    models.PositiveIntegerField(
                        default=1,
                        validators=[django.core.validators.MinValueValidator(1)],
                    ),
                ),
                ("pontos_recompensa", models.PositiveIntegerField(default=0)),
                ("ativa", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ["categoria", "nome"],
            },
        ),
        migrations.CreateModel(
            name="ConquistaAluno",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("progresso_atual", models.PositiveIntegerField(default=0)),
                ("desbloqueada", models.BooleanField(default=False)),
                ("data_desbloqueio", models.DateTimeField(blank=True, null=True)),
                (
                    "aluno",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="conquistas",
                        to="jogo.aluno",
                    ),
                ),
                (
                    "conquista",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="alunos",
                        to="jogo.conquista",
                    ),
                ),
            ],
            options={
                "ordering": ["-desbloqueada", "conquista__categoria", "conquista__nome"],
            },
        ),
        migrations.AddConstraint(
            model_name="conquistaaluno",
            constraint=models.UniqueConstraint(
                fields=("aluno", "conquista"),
                name="unique_achievement_per_student",
            ),
        ),
        migrations.RunPython(
            criar_conquistas_iniciais,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
