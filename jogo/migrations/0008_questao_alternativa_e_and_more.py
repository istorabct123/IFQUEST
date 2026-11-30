from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("jogo", "0007_importacao_apostila_origemquestao"),
    ]

    operations = [
        migrations.AddField(
            model_name="questao",
            name="alternativa_e",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterField(
            model_name="questao",
            name="resposta_correta",
            field=models.CharField(
                choices=[
                    ("a", "Alternativa A"),
                    ("b", "Alternativa B"),
                    ("c", "Alternativa C"),
                    ("d", "Alternativa D"),
                    ("e", "Alternativa E"),
                ],
                max_length=1,
            ),
        ),
    ]
