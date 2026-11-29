import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("jogo", "0003_aluno_lives_streak"),
    ]

    operations = [
        migrations.CreateModel(
            name="Conteudo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("titulo", models.CharField(max_length=180)),
                ("descricao", models.TextField(blank=True)),
                ("ordem", models.PositiveIntegerField()),
                ("material_teorico", models.TextField()),
                ("exemplos_praticos", models.TextField()),
                (
                    "disciplina",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="conteudos",
                        to="jogo.disciplina",
                    ),
                ),
                (
                    "prerequisito",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="proximos_conteudos",
                        to="jogo.conteudo",
                    ),
                ),
            ],
            options={
                "ordering": ["disciplina__nome", "ordem", "id"],
            },
        ),
        migrations.CreateModel(
            name="ProgressoConteudo",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "situacao",
                    models.CharField(
                        choices=[
                            ("pendente", "Pendente"),
                            ("em_andamento", "Em andamento"),
                            ("concluido", "Concluído"),
                        ],
                        default="pendente",
                        max_length=16,
                    ),
                ),
                (
                    "aproveitamento",
                    models.PositiveSmallIntegerField(
                        default=0,
                        validators=[
                            django.core.validators.MinValueValidator(0),
                            django.core.validators.MaxValueValidator(100),
                        ],
                    ),
                ),
                ("tentativas", models.PositiveIntegerField(default=0)),
                ("ultima_atividade", models.DateTimeField(blank=True, null=True)),
                ("data_conclusao", models.DateTimeField(blank=True, null=True)),
                (
                    "aluno",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="progresso_conteudos",
                        to="jogo.aluno",
                    ),
                ),
                (
                    "conteudo",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="progressos",
                        to="jogo.conteudo",
                    ),
                ),
            ],
        ),
        migrations.AddField(
            model_name="questao",
            name="conteudo",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="questoes",
                to="jogo.conteudo",
            ),
        ),
        migrations.AddConstraint(
            model_name="conteudo",
            constraint=models.UniqueConstraint(
                fields=("disciplina", "ordem"),
                name="unique_content_order_per_discipline",
            ),
        ),
        migrations.AddConstraint(
            model_name="progressoconteudo",
            constraint=models.UniqueConstraint(
                fields=("aluno", "conteudo"),
                name="unique_student_content_progress",
            ),
        ),
    ]
