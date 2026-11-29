from django.contrib import admin
from .models import (
    Aluno,
    Conquista,
    ConquistaAluno,
    Conteudo,
    Disciplina,
    Meta,
    ProgressoConteudo,
    Questao,
    Ranking,
    RespostaAluno,
    SessaoJogo,
)


class QuestaoInline(admin.TabularInline):
    model = Questao
    extra = 1


class DisciplinaAdmin(admin.ModelAdmin):
    list_display = ('nome',)
    inlines = [QuestaoInline]


class QuestaoAdmin(admin.ModelAdmin):
    list_display = ('disciplina', 'conteudo', 'enunciado', 'nivel', 'resposta_correta')
    list_filter = ('disciplina', 'conteudo', 'nivel')
    search_fields = ('enunciado',)


class ConteudoAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'disciplina', 'ordem', 'prerequisito')
    list_filter = ('disciplina',)
    search_fields = ('titulo', 'descricao')
    ordering = ('disciplina__nome', 'ordem')


class ProgressoConteudoAdmin(admin.ModelAdmin):
    list_display = ('aluno', 'conteudo', 'situacao', 'aproveitamento', 'tentativas', 'ultima_atividade')
    list_filter = ('situacao', 'conteudo__disciplina')
    search_fields = ('aluno__usuario__username', 'conteudo__titulo')
    readonly_fields = ('aluno', 'conteudo', 'situacao', 'aproveitamento', 'tentativas', 'ultima_atividade', 'data_conclusao')


class ConquistaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'categoria', 'criterio', 'quantidade_necessaria', 'pontos_recompensa', 'ativa')
    list_filter = ('categoria', 'criterio', 'ativa')
    search_fields = ('codigo', 'nome', 'descricao')


class ConquistaAlunoAdmin(admin.ModelAdmin):
    list_display = ('aluno', 'conquista', 'progresso_atual', 'desbloqueada', 'data_desbloqueio')
    list_filter = ('desbloqueada', 'conquista__categoria')
    search_fields = ('aluno__usuario__username', 'conquista__nome')
    readonly_fields = ('aluno', 'conquista', 'progresso_atual', 'desbloqueada', 'data_desbloqueio')


admin.site.register(Disciplina, DisciplinaAdmin)
admin.site.register(Conteudo, ConteudoAdmin)
admin.site.register(ProgressoConteudo, ProgressoConteudoAdmin)
admin.site.register(Questao, QuestaoAdmin)
admin.site.register(Aluno)
admin.site.register(SessaoJogo)
admin.site.register(RespostaAluno)
admin.site.register(Meta)
admin.site.register(Ranking)
admin.site.register(Conquista, ConquistaAdmin)
admin.site.register(ConquistaAluno, ConquistaAlunoAdmin)