from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('jogo', '0002_alter_questao_fonte'),
    ]

    operations = [
        migrations.AddField(
            model_name='aluno',
            name='vidas',
            field=models.PositiveSmallIntegerField(default=5),
        ),
        migrations.AddField(
            model_name='aluno',
            name='vidas_atualizadas_em',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='aluno',
            name='dias_seguidos',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='aluno',
            name='maior_streak',
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='aluno',
            name='ultimo_dia_ativo',
            field=models.DateField(blank=True, null=True),
        ),
    ]
