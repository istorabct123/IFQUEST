# jogo/models.py
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Disciplina(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    descricao = models.TextField(blank=True)

    def __str__(self):
        return self.nome


class Aluno(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    matricula = models.CharField(max_length=20, unique=True)
    curso = models.CharField(max_length=100, blank=True)
    pontuacao_total = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.usuario.get_full_name() or self.usuario.username

    def media_por_disciplina(self, disciplina):
        sessoes = self.sessaojogo_set.filter(disciplina=disciplina)
        if not sessoes.exists():
            return None
        return sessoes.aggregate(media=models.Avg("nota"))["media"]

    def disciplinas_prioritarias(self):
        prioritarias = []
        for disciplina in Disciplina.objects.all():
            media = self.media_por_disciplina(disciplina)
            if media is not None and media < 6.0:
                prioritarias.append(disciplina)
        return prioritarias


class Questao(models.Model):
    NIVEL_CHOICES = [
        ("facil", "Fácil"),
        ("medio", "Médio"),
        ("dificil", "Difícil"),
    ]

    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, related_name="questoes")
    enunciado = models.TextField()
    alternativa_a = models.CharField(max_length=255)
    alternativa_b = models.CharField(max_length=255)
    alternativa_c = models.CharField(max_length=255)
    alternativa_d = models.CharField(max_length=255)
    resposta_correta = models.CharField(max_length=1, choices=[("a", "A"), ("b", "B"), ("c", "C"), ("d", "D")])
    nivel = models.CharField(max_length=10, choices=NIVEL_CHOICES, default="medio")

    ano_prova = models.PositiveIntegerField()
    edicao_prova = models.CharField(max_length=100, help_text="Ex: Processo Seletivo IFRN 2023.1")
    fonte = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"[{self.disciplina}] {self.enunciado[:50]}..."


class SessaoJogo(models.Model):
    aluno = models.ForeignKey(Aluno, on_delete=models.CASCADE)
    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE)
    data_inicio = models.DateTimeField(auto_now_add=True)
    data_fim = models.DateTimeField(null=True, blank=True)
    pontuacao = models.PositiveIntegerField(default=0)
    nota = models.FloatField(null=True, blank=True)
    tempo_medio_resposta = models.FloatField(null=True, blank=True)

    def __str__(self):
        return f"{self.aluno} - {self.disciplina} - {self.data_inicio:%d/%m/%Y}"


class RespostaAluno(models.Model):
    sessao = models.ForeignKey(SessaoJogo, on_delete=models.CASCADE, related_name="respostas")
    questao = models.ForeignKey(Questao, on_delete=models.CASCADE)
    resposta_escolhida = models.CharField(max_length=1)
    correta = models.BooleanField()
    tempo_resposta = models.FloatField()

    def __str__(self):
        return f"{self.sessao} - Q{self.questao_id}"


class Meta(models.Model):
    aluno = models.ForeignKey(Aluno, on_delete=models.CASCADE)
    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE)
    nota_alvo = models.FloatField(
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)]
    )
    concluida = models.BooleanField(default=False)
    data_criacao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.aluno} - Meta {self.disciplina}: {self.nota_alvo}"


class Ranking(models.Model):
    aluno = models.OneToOneField(Aluno, on_delete=models.CASCADE)
    pontuacao_acumulada = models.PositiveIntegerField(default=0)
    tempo_medio_geral = models.FloatField(default=0.0)

    class Meta:
        ordering = ["-pontuacao_acumulada", "tempo_medio_geral"]

    def __str__(self):
        return f"{self.aluno} - {self.pontuacao_acumulada} pts"