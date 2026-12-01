from django.contrib import admin
from django.shortcuts import render
from django.urls import path
import unicodedata

from .forms import ImportarQuestoesForm
from .services.importador_json import ImportadorQuestoesJson
from .models import (
    Aluno,
    BloqueioAluno,
    Conquista,
    ConquistaAluno,
    Conteudo,
    DenunciaPerfil,
    Disciplina,
    Meta,
    ProgressoConteudo,
    Questao,
    Ranking,
    RelacionamentoAluno,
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
    change_list_template = "admin/jogo/questao/change_list.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "importar-questoes/",
                self.admin_site.admin_view(self.importar_questoes),
                name="jogo_importar_questoes",
            ),
        ]
        return custom_urls + urls

    def _normalizar_nome_disciplina(self, nome):
        nome = unicodedata.normalize("NFKC", str(nome or "")).strip().lower()
        return " ".join(nome.split())

    def importar_questoes(self, request):
        form = ImportarQuestoesForm(request.POST or None, request.FILES or None)
        contexto = {
            "title": "Importar questões de apostilas",
            "opts": self.model._meta,
            "form": form,
            "analise": None,
            "relatorio": None,
        }

        if request.method == "POST" and request.POST.get("acao") == "confirmar":
            analise = request.session.get("ifquest_importacao_json")
            disciplina_id = request.POST.get("disciplina")
            if not analise or not disciplina_id:
                form.add_error(None, "Analise o arquivo novamente antes de confirmar.")
            else:
                try:
                    disciplina = Disciplina.objects.get(pk=disciplina_id)
                    relatorio = ImportadorQuestoesJson(disciplina).importar(
                        analise,
                        disciplina,
                        request.user,
                    )
                    request.session.pop("ifquest_importacao_json", None)
                    contexto["relatorio"] = relatorio
                except Exception as exc:
                    form.add_error(None, f"Falha durante a importação: {exc}")
            return render(request, "admin/jogo/importar_questoes.html", contexto)

        if request.method == "POST" and request.POST.get("acao") == "analisar":
            if form.is_valid():
                try:
                    disciplina = form.cleaned_data["disciplina"]
                    analise = ImportadorQuestoesJson(disciplina).analisar(
                        form.cleaned_data["arquivo"]
                    )

                    if disciplina is None:
                        nome_normalizado = self._normalizar_nome_disciplina(
                            analise["materia_nome"]
                        )
                        correspondencias = [
                            item for item in Disciplina.objects.all()
                            if self._normalizar_nome_disciplina(item.nome) == nome_normalizado
                        ]
                        if len(correspondencias) == 1:
                            disciplina = correspondencias[0]
                            form.cleaned_data["disciplina"] = disciplina
                            analise["disciplina_auto"] = disciplina.nome

                    if disciplina is None:
                        form.add_error(
                            "disciplina",
                            "Não foi encontrada uma correspondência segura. Selecione a disciplina.",
                        )
                    else:
                        analise["disciplina_id"] = disciplina.pk
                        request.session["ifquest_importacao_json"] = analise
                        contexto["analise"] = analise
                        contexto["disciplina_selecionada"] = disciplina
                except ValueError as exc:
                    form.add_error("arquivo", str(exc))

        return render(request, "admin/jogo/importar_questoes.html", contexto)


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
admin.site.register(RelacionamentoAluno)
admin.site.register(BloqueioAluno)


@admin.register(DenunciaPerfil)
class DenunciaPerfilAdmin(admin.ModelAdmin):
    list_display = ("denunciado", "denunciante", "motivo", "criada_em", "resolvida")
    list_filter = ("motivo", "resolvida")
    search_fields = (
        "denunciante__usuario__username",
        "denunciado__usuario__username",
        "detalhes",
    )
    readonly_fields = ("denunciante", "denunciado", "motivo", "detalhes", "criada_em")