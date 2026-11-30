import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("jogo", "0006_alter_questao_resposta_correta"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ImportacaoApostila",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sistema_origem", models.CharField(default="REVISOR", max_length=50)),
                ("id_apostila_externo", models.CharField(max_length=100)),
                ("nome_apostila", models.CharField(max_length=255)),
                ("data_importacao", models.DateTimeField(auto_now_add=True)),
                (
                    "criado_por",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="importacoes_apostilas",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "disciplina",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="importacoes_apostilas",
                        to="jogo.disciplina",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("sistema_origem", "id_apostila_externo"),
                        name="unique_external_workbook_import",
                    )
                ],
            },
        ),
        migrations.CreateModel(
            name="OrigemQuestao",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("sistema_origem", models.CharField(default="REVISOR", max_length=50)),
                ("id_apostila_externo", models.CharField(max_length=100)),
                ("id_questao_externo", models.CharField(max_length=100)),
                (
                    "importacao",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="questoes",
                        to="jogo.importacaoapostila",
                    ),
                ),
                (
                    "questao",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="origem_importacao",
                        to="jogo.questao",
                    ),
                ),
            ],
            options={
                "constraints": [
                    models.UniqueConstraint(
                        fields=("sistema_origem", "id_apostila_externo", "id_questao_externo"),
                        name="unique_external_question_origin",
                    )
                ],
            },
        ),
    ]
