# jogo/models.py
from datetime import timedelta

from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.utils import timezone


VIDAS_MAXIMAS = 5


class Disciplina(models.Model):
    nome = models.CharField(max_length=100, unique=True)
    descricao = models.TextField(blank=True)

    def __str__(self):
        return self.nome


class Conteudo(models.Model):
    disciplina = models.ForeignKey(
        Disciplina,
        on_delete=models.CASCADE,
        related_name="conteudos",
    )
    titulo = models.CharField(max_length=180)
    descricao = models.TextField(blank=True)
    ordem = models.PositiveIntegerField()
    material_teorico = models.TextField()
    exemplos_praticos = models.TextField()
    prerequisito = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="proximos_conteudos",
    )

    class Meta:
        ordering = ["disciplina__nome", "ordem", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["disciplina", "ordem"],
                name="unique_content_order_per_discipline",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.prerequisito_id:
            return
        if self.prerequisito_id == self.pk:
            raise ValidationError({"prerequisito": "Um conteúdo não pode ser pré-requisito de si mesmo."})
        if self.prerequisito.disciplina_id != self.disciplina_id:
            raise ValidationError({"prerequisito": "O pré-requisito deve pertencer à mesma disciplina."})
        if self.prerequisito.ordem >= self.ordem:
            raise ValidationError({"prerequisito": "O pré-requisito deve aparecer antes na trilha."})

    def __str__(self):
        return f"{self.disciplina} · {self.ordem}. {self.titulo}"


class ProgressoConteudo(models.Model):
    class Situacao(models.TextChoices):
        PENDENTE = "pendente", "Pendente"
        EM_ANDAMENTO = "em_andamento", "Em andamento"
        CONCLUIDO = "concluido", "Concluído"

    aluno = models.ForeignKey(
        "Aluno",
        on_delete=models.CASCADE,
        related_name="progresso_conteudos",
    )
    conteudo = models.ForeignKey(
        Conteudo,
        on_delete=models.CASCADE,
        related_name="progressos",
    )
    situacao = models.CharField(
        max_length=16,
        choices=Situacao.choices,
        default=Situacao.PENDENTE,
    )
    aproveitamento = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    tentativas = models.PositiveIntegerField(default=0)
    questoes_respondidas = models.PositiveIntegerField(default=0)
    questoes_corretas = models.PositiveIntegerField(default=0)
    ultima_atividade = models.DateTimeField(null=True, blank=True)
    data_conclusao = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["aluno", "conteudo"],
                name="unique_student_content_progress",
            ),
        ]

    def __str__(self):
        return f"{self.aluno} · {self.conteudo} · {self.get_situacao_display()}"


class Conquista(models.Model):
    class Categoria(models.TextChoices):
        ESTUDO = "estudo", "Estudo"
        CONSTANCIA = "constancia", "Constância"
        DESEMPENHO = "desempenho", "Desempenho"
        EXPLORACAO = "exploracao", "Exploração"

    class Criterio(models.TextChoices):
        QUESTOES_RESPONDIDAS = "questoes_respondidas", "Questões respondidas"
        QUESTOES_CORRETAS = "questoes_corretas", "Questões corretas"
        DIAS_SEGUIDOS = "dias_seguidos", "Dias consecutivos"
        CONTEUDOS_CONCLUIDOS = "conteudos_concluidos", "Conteúdos concluídos"
        APROVEITAMENTO_DISCIPLINA = "aproveitamento_disciplina", "Aproveitamento em uma disciplina"
        DISCIPLINAS_ESTUDADAS = "disciplinas_estudadas", "Disciplinas estudadas"
        QUIZZES_PERFEITOS = "quizzes_perfeitos", "Quizzes sem erros"

    codigo = models.SlugField(max_length=60, unique=True)
    nome = models.CharField(max_length=100)
    descricao = models.TextField()
    icone = models.CharField(max_length=16, default="🏅")
    categoria = models.CharField(max_length=16, choices=Categoria.choices)
    criterio = models.CharField(max_length=32, choices=Criterio.choices)
    quantidade_necessaria = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
    )
    pontos_recompensa = models.PositiveIntegerField(default=0)
    ativa = models.BooleanField(default=True)

    class Meta:
        ordering = ["categoria", "nome"]

    def __str__(self):
        return self.nome


class ConquistaAluno(models.Model):
    aluno = models.ForeignKey(
        "Aluno",
        on_delete=models.CASCADE,
        related_name="conquistas",
    )
    conquista = models.ForeignKey(
        Conquista,
        on_delete=models.CASCADE,
        related_name="alunos",
    )
    progresso_atual = models.PositiveIntegerField(default=0)
    desbloqueada = models.BooleanField(default=False)
    data_desbloqueio = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["aluno", "conquista"],
                name="unique_achievement_per_student",
            ),
        ]
        ordering = ["-desbloqueada", "conquista__categoria", "conquista__nome"]

    def __str__(self):
        return f"{self.aluno} · {self.conquista}"


class Aluno(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE)
    matricula = models.CharField(max_length=20, unique=True)
    curso = models.CharField(max_length=100, blank=True)
    nome_publico = models.CharField(max_length=80, blank=True)
    perfil_publico = models.BooleanField(default=False)
    estatisticas_publicas = models.BooleanField(default=False)
    conquistas_publicas = models.BooleanField(default=False)
    pontuacao_total = models.PositiveIntegerField(default=0)
    vidas = models.PositiveSmallIntegerField(default=VIDAS_MAXIMAS)
    vidas_atualizadas_em = models.DateField(null=True, blank=True)
    dias_seguidos = models.PositiveIntegerField(default=0)
    maior_streak = models.PositiveIntegerField(default=0)
    ultimo_dia_ativo = models.DateField(null=True, blank=True)

    def __str__(self):
        return self.usuario.get_full_name() or self.usuario.username

    @property
    def streak_atual(self):
        if self.ultimo_dia_ativo is None:
            return 0
        dias_sem_atividade = (timezone.localdate() - self.ultimo_dia_ativo).days
        return self.dias_seguidos if 0 <= dias_sem_atividade <= 1 else 0

    def atualizar_vidas(self):
        hoje = timezone.localdate()
        if self.vidas_atualizadas_em is None:
            self.vidas_atualizadas_em = hoje
            self.save(update_fields=["vidas_atualizadas_em"])
        elif self.vidas_atualizadas_em < hoje:
            self.vidas = VIDAS_MAXIMAS
            self.vidas_atualizadas_em = hoje
            self.save(update_fields=["vidas", "vidas_atualizadas_em"])
        return self.vidas

    def registrar_dia_ativo(self):
        hoje = timezone.localdate()
        if self.ultimo_dia_ativo == hoje:
            return

        if self.ultimo_dia_ativo == hoje - timedelta(days=1):
            self.dias_seguidos += 1
        else:
            self.dias_seguidos = 1

        self.maior_streak = max(self.maior_streak, self.dias_seguidos)
        self.ultimo_dia_ativo = hoje
        self.save(update_fields=["dias_seguidos", "maior_streak", "ultimo_dia_ativo"])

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


class RelacionamentoAluno(models.Model):
    seguidor = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="seguindo",
    )
    seguido = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="seguidores",
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["seguidor", "seguido"],
                name="unique_student_follow",
            ),
            models.CheckConstraint(
                condition=~models.Q(seguidor=models.F("seguido")),
                name="student_cannot_follow_self",
            ),
        ]
        ordering = ["-criado_em"]


class BloqueioAluno(models.Model):
    bloqueador = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="bloqueios_enviados",
    )
    bloqueado = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="bloqueios_recebidos",
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["bloqueador", "bloqueado"],
                name="unique_student_block",
            ),
            models.CheckConstraint(
                condition=~models.Q(bloqueador=models.F("bloqueado")),
                name="student_cannot_block_self",
            ),
        ]


class DenunciaPerfil(models.Model):
    class Motivo(models.TextChoices):
        SPAM = "spam", "Spam"
        ASSÉDIO = "assedio", "Assédio ou comportamento abusivo"
        CONTEUDO = "conteudo", "Conteúdo impróprio"
        OUTRO = "outro", "Outro"

    denunciante = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="denuncias_enviadas",
    )
    denunciado = models.ForeignKey(
        Aluno,
        on_delete=models.CASCADE,
        related_name="denuncias_recebidas",
    )
    motivo = models.CharField(max_length=12, choices=Motivo.choices)
    detalhes = models.CharField(max_length=1000, blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)
    resolvida = models.BooleanField(default=False)

    class Meta:
        ordering = ["-criada_em"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(denunciante=models.F("denunciado")),
                name="student_cannot_report_self",
            ),
        ]


class Questao(models.Model):
    NIVEL_CHOICES = [
        ("facil", "Fácil"),
        ("medio", "Médio"),
        ("dificil", "Difícil"),
    ]

    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, related_name="questoes")
    enunciado = models.TextField()
    alternativa_a = models.TextField()
    alternativa_b = models.TextField()
    alternativa_c = models.TextField()
    alternativa_d = models.TextField()
    alternativa_e = models.TextField(blank=True)
    resposta_correta = models.CharField(
        max_length=1,
        choices=[
            ("a", "Alternativa A"),
            ("b", "Alternativa B"),
            ("c", "Alternativa C"),
            ("d", "Alternativa D"),
            ("e", "Alternativa E"),
        ],
    )
    nivel = models.CharField(max_length=10, choices=NIVEL_CHOICES, default="medio")

    ano_prova = models.PositiveIntegerField()
    edicao_prova = models.CharField(max_length=100, help_text="Ex: Processo Seletivo IFRN 2023.1")
    fonte = models.CharField(max_length=255, blank=True)
    conteudo = models.ForeignKey(
        Conteudo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questoes",
    )

    def clean(self):
        super().clean()
        alternativas = {
            "a": self.alternativa_a,
            "b": self.alternativa_b,
            "c": self.alternativa_c,
            "d": self.alternativa_d,
            "e": self.alternativa_e,
        }
        if not all(str(alternativas[letra] or "").strip() for letra in ("a", "b", "c", "d")):
            raise ValidationError({"alternativa_d": "As alternativas A, B, C e D são obrigatórias."})
        if self.resposta_correta == "e" and not str(self.alternativa_e or "").strip():
            raise ValidationError({
                "alternativa_e": "Informe a alternativa E ou altere o gabarito.",
            })
        if (
            self.conteudo_id
            and self.disciplina_id != self.conteudo.disciplina_id
        ):
            raise ValidationError({
                "conteudo": "O conteúdo deve pertencer à mesma disciplina da questão."
            })

    def __str__(self):
        return f"[{self.disciplina}] {self.enunciado[:50]}..."


class ImportacaoApostila(models.Model):
    sistema_origem = models.CharField(max_length=50, default="REVISOR")
    id_apostila_externo = models.CharField(max_length=100)
    nome_apostila = models.CharField(max_length=255)
    disciplina = models.ForeignKey(
        Disciplina,
        on_delete=models.PROTECT,
        related_name="importacoes_apostilas",
    )
    data_importacao = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="importacoes_apostilas",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["sistema_origem", "id_apostila_externo"],
                name="unique_external_workbook_import",
            )
        ]

    def __str__(self):
        return self.nome_apostila


class OrigemQuestao(models.Model):
    questao = models.OneToOneField(
        Questao,
        on_delete=models.CASCADE,
        related_name="origem_importacao",
    )
    sistema_origem = models.CharField(max_length=50, default="REVISOR")
    id_apostila_externo = models.CharField(max_length=100)
    id_questao_externo = models.CharField(max_length=100)
    importacao = models.ForeignKey(
        ImportacaoApostila,
        on_delete=models.PROTECT,
        related_name="questoes",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["sistema_origem", "id_apostila_externo", "id_questao_externo"],
                name="unique_external_question_origin",
            )
        ]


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