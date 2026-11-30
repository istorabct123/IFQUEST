from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("jogo", "0008_questao_alternativa_e_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="questao",
            name="alternativa_a",
            field=models.TextField(),
        ),
        migrations.AlterField(
            model_name="questao",
            name="alternativa_b",
            field=models.TextField(),
        ),
        migrations.AlterField(
            model_name="questao",
            name="alternativa_c",
            field=models.TextField(),
        ),
        migrations.AlterField(
            model_name="questao",
            name="alternativa_d",
            field=models.TextField(),
        ),
        migrations.AlterField(
            model_name="questao",
            name="alternativa_e",
            field=models.TextField(blank=True),
        ),
    ]
