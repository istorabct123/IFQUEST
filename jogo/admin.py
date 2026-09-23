from django.contrib import admin
from .models import Disciplina, Aluno, Questao, SessaoJogo, RespostaAluno, Meta, Ranking


class QuestaoInline(admin.TabularInline):
    model = Questao
    extra = 1


class DisciplinaAdmin(admin.ModelAdmin):
    list_display = ('nome',)
    inlines = [QuestaoInline]


class QuestaoAdmin(admin.ModelAdmin):
    list_display = ('disciplina', 'enunciado', 'nivel', 'resposta_correta')
    list_filter = ('disciplina', 'nivel')


admin.site.register(Disciplina, DisciplinaAdmin)
admin.site.register(Questao, QuestaoAdmin)
admin.site.register(Aluno)
admin.site.register(SessaoJogo)
admin.site.register(RespostaAluno)
admin.site.register(Meta)
admin.site.register(Ranking)