from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Aluno,
    Conquista,
    ConquistaAluno,
    Conteudo,
    Disciplina,
    ProgressoConteudo,
    Questao,
    Ranking,
    RespostaAluno,
    SessaoJogo,
    VIDAS_MAXIMAS,
)
from .achievement_service import atualizar_conquistas
from .forms import ImportarQuestoesForm
from .services.importador_json import ImportadorQuestoesJson
import json


class JsonImportTests(TestCase):
    def setUp(self):
        self.disciplina = Disciplina.objects.create(nome="Português")

    def arquivo_json(self, dados):
        conteudo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        return SimpleUploadedFile("apostila.json", conteudo, content_type="application/json")

    def dados_validos(self):
        return {
            "tipo_exportacao": "apostila",
            "exportado_em": "2026-11-29T18:33:51Z",
            "apostila": {
                "id": 4,
                "nome": "Apostila de Português",
                "materia": {"id": 4, "nome": "Português"},
            },
            "questoes": [
                {
                    "id": 5868,
                    "assunto": "Texto",
                    "enunciado": "Qual é a alternativa correta?",
                    "banca": "CFN",
                    "ano": 2016,
                    "tipo": "multipla_escolha",
                    "alternativa_correta": 3,
                    "alternativas": [
                        {"letra": "A", "texto": "Primeira", "correta": False},
                        {"letra": "B", "texto": "Segunda", "correta": False},
                        {"letra": "C", "texto": "Terceira", "correta": False},
                        {"letra": "D", "texto": "Quarta", "correta": True},
                    ],
                }
            ],
        }

    def test_importa_apostila_valida_e_repete_como_duplicata(self):
        importador = ImportadorQuestoesJson(self.disciplina)
        analise = importador.analisar(self.arquivo_json(self.dados_validos()))
        relatorio = importador.importar(
            analise,
            self.disciplina,
            User.objects.create_superuser("admin", "admin@example.com", "senha"),
        )
        self.assertEqual(relatorio["importadas"], 1)
        self.assertTrue(Questao.objects.filter(disciplina=self.disciplina).exists())

        repetida = importador.analisar(self.arquivo_json(self.dados_validos()))
        relatorio2 = importador.importar(repetida, self.disciplina, User.objects.create(username="admin2"))
        self.assertEqual(relatorio2["duplicadas"], 1)
        self.assertEqual(Questao.objects.filter(disciplina=self.disciplina).count(), 1)

    def test_rejeita_questao_sem_alternativas(self):
        dados = self.dados_validos()
        dados["questoes"][0]["alternativas"] = []
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        self.assertFalse(analise["preview"][0]["valida"])
        self.assertIn("A questão não possui alternativas.", analise["preview"][0]["erros"])

    def test_rejeita_gabarito_invalido_e_divergente(self):
        dados = self.dados_validos()
        dados["questoes"][0]["alternativa_correta"] = 9
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        self.assertFalse(analise["preview"][0]["valida"])

        dados = self.dados_validos()
        dados["questoes"][0]["alternativa_correta"] = 0
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        self.assertFalse(analise["preview"][0]["valida"])
        self.assertTrue(
            any("diverge" in erro for erro in analise["preview"][0]["erros"])
        )

    def test_rejeita_json_corrompido(self):
        arquivo = SimpleUploadedFile("apostila.json", b"{ invalido", content_type="application/json")
        with self.assertRaises(ValueError):
            ImportadorQuestoesJson(self.disciplina).analisar(arquivo)

    def test_limite_json_e_de_50_mb_e_valida_antes_do_processamento(self):
        arquivo_valido = SimpleUploadedFile(
            "apostila.json",
            b" " * (50 * 1024 * 1024),
            content_type="application/json",
        )
        form = ImportarQuestoesForm(
            data={},
            files={"arquivo": arquivo_valido},
        )
        self.assertTrue(form.is_valid())

        arquivo_grande = SimpleUploadedFile(
            "apostila.json",
            b" " * (50 * 1024 * 1024 + 1),
            content_type="application/json",
        )
        form = ImportarQuestoesForm(
            data={},
            files={"arquivo": arquivo_grande},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("limite de 50 MB", " ".join(form.errors["arquivo"]))

        with self.assertRaisesRegex(ValueError, "limite de 50 MB"):
            ImportadorQuestoesJson(self.disciplina).analisar(arquivo_grande)

    def test_importa_questao_com_alternativa_e(self):
        dados = self.dados_validos()
        dados["questoes"][0]["alternativa_correta"] = 4
        dados["questoes"][0]["alternativas"] = [
            {"letra": "A", "texto": "Primeira", "correta": False},
            {"letra": "B", "texto": "Segunda", "correta": False},
            {"letra": "C", "texto": "Terceira", "correta": False},
            {"letra": "D", "texto": "Quarta", "correta": False},
            {"letra": "E", "texto": "Quinta", "correta": True},
        ]
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        self.assertTrue(analise["preview"][0]["valida"])
        self.assertEqual(analise["preview"][0]["gabarito"], "e")

        relatorio = ImportadorQuestoesJson(self.disciplina).importar(
            analise,
            self.disciplina,
            User.objects.create_superuser("admin-e", "admin-e@example.com", "senha"),
        )
        questao = Questao.objects.get(disciplina=self.disciplina)
        self.assertEqual(relatorio["importadas"], 1)
        self.assertEqual(questao.alternativa_e, "Quinta")
        self.assertEqual(questao.resposta_correta, "e")

    def test_rejeita_alternativas_inconsecutivas_ou_fora_do_limite(self):
        dados = self.dados_validos()
        dados["questoes"][0]["alternativas"] = [
            {"letra": "A", "texto": "Primeira", "correta": False},
            {"letra": "B", "texto": "Segunda", "correta": False},
            {"letra": "C", "texto": "Terceira", "correta": False},
            {"letra": "E", "texto": "Quinta", "correta": True},
        ]
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        self.assertFalse(analise["preview"][0]["valida"])
        self.assertTrue(
            any("consecutivas" in erro for erro in analise["preview"][0]["erros"])
        )

        dados = self.dados_validos()
        dados["questoes"][0]["alternativas"].append(
            {"letra": "F", "texto": "Sexta", "correta": False}
        )
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        self.assertFalse(analise["preview"][0]["valida"])

    def test_importa_alternativas_maiores_que_255_caracteres(self):
        dados = self.dados_validos()
        dados["questoes"][0]["alternativas"][0]["texto"] = "A" * 291
        dados["questoes"][0]["alternativas"][1]["texto"] = "B" * 468
        dados["questoes"][0]["alternativas"][2]["texto"] = "C" * 281
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        admin = User.objects.create_superuser("admin-long", "long@example.com", "senha")
        relatorio = ImportadorQuestoesJson(self.disciplina).importar(
            analise,
            self.disciplina,
            admin,
        )
        questao = Questao.objects.get(disciplina=self.disciplina)
        self.assertEqual(relatorio["importadas"], 1)
        self.assertEqual(len(questao.alternativa_a), 291)
        self.assertEqual(len(questao.alternativa_b), 468)
        self.assertEqual(len(questao.alternativa_c), 281)

    def test_rejeita_ano_ausente_com_nome_do_campo_e_id(self):
        dados = self.dados_validos()
        dados["questoes"][0]["ano"] = None
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        admin = User.objects.create_superuser("admin-year", "year@example.com", "senha")
        relatorio = ImportadorQuestoesJson(self.disciplina).importar(
            analise,
            self.disciplina,
            admin,
        )
        self.assertEqual(relatorio["rejeitadas"], 1)
        self.assertEqual(relatorio["erros"][0]["id_externo"], "5868")
        self.assertIn("ano_prova", relatorio["erros"][0]["erros"][0])

    def test_responde_alternativa_e_e_preserva_historico(self):
        dados = self.dados_validos()
        dados["questoes"][0]["alternativa_correta"] = 4
        dados["questoes"][0]["alternativas"] = [
            {"letra": "A", "texto": "Primeira", "correta": False},
            {"letra": "B", "texto": "Segunda", "correta": False},
            {"letra": "C", "texto": "Terceira", "correta": False},
            {"letra": "D", "texto": "Quarta", "correta": False},
            {"letra": "E", "texto": "Quinta", "correta": True},
        ]
        analise = ImportadorQuestoesJson(self.disciplina).analisar(self.arquivo_json(dados))
        admin = User.objects.create_superuser("respostas-admin", "resp@example.com", "senha")
        ImportadorQuestoesJson(self.disciplina).importar(analise, self.disciplina, admin)
        questao = Questao.objects.get(disciplina=self.disciplina)

        usuario = User.objects.create_user(username="aluno-e")
        aluno = Aluno.objects.create(
            usuario=usuario,
            matricula="ALUNO-E",
            vidas_atualizadas_em=timezone.localdate(),
        )
        sessao = SessaoJogo.objects.create(aluno=aluno, disciplina=self.disciplina)
        self.client.force_login(usuario)
        session = self.client.session
        session["sessao_id"] = sessao.pk
        session.save()

        response = self.client.post(
            reverse("jogo:responder", args=[questao.pk]),
            {"resposta": "e"},
        )
        resposta = RespostaAluno.objects.get(sessao=sessao, questao=questao)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(resposta.resposta_escolhida, "e")
        self.assertTrue(resposta.correta)


class StreakAndLivesTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="estudante")
        self.aluno = Aluno.objects.create(
            usuario=self.user,
            matricula="20260001",
            vidas_atualizadas_em=timezone.localdate(),
        )
        self.disciplina = Disciplina.objects.create(nome="Matemática")
        self.questao = Questao.objects.create(
            disciplina=self.disciplina,
            enunciado="Quanto é 2 + 2?",
            alternativa_a="4",
            alternativa_b="5",
            alternativa_c="6",
            alternativa_d="7",
            resposta_correta="a",
            nivel="medio",
            ano_prova=2026,
            edicao_prova="Teste",
        )
        self.sessao = SessaoJogo.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
        )
        self.client.force_login(self.user)
        session = self.client.session
        session["sessao_id"] = self.sessao.id
        session.save()

    def test_incorrect_answer_consumes_one_life_and_duplicate_does_not_consume_again(self):
        url = reverse("jogo:responder", args=[self.questao.id])

        self.client.post(url, {"resposta": "b"})
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.vidas, VIDAS_MAXIMAS - 1)
        self.assertEqual(self.aluno.streak_atual, 1)

        self.client.post(url, {"resposta": "b"})
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.vidas, VIDAS_MAXIMAS - 1)
        self.assertEqual(RespostaAluno.objects.filter(sessao=self.sessao).count(), 1)

    def test_correct_answer_points_are_not_added_twice_on_resubmission(self):
        url = reverse("jogo:responder", args=[self.questao.id])

        self.client.post(url, {"resposta": "a"})
        self.client.post(url, {"resposta": "a"})
        self.sessao.refresh_from_db()

        self.assertEqual(self.sessao.pontuacao, 20)
        self.assertEqual(RespostaAluno.objects.filter(sessao=self.sessao).count(), 1)

    def test_lives_refill_after_the_day_changes(self):
        hoje = timezone.localdate()
        self.aluno.vidas = 2
        self.aluno.vidas_atualizadas_em = hoje - timedelta(days=1)
        self.aluno.save()

        with patch("jogo.models.timezone.localdate", return_value=hoje):
            self.aluno.atualizar_vidas()

        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.vidas, VIDAS_MAXIMAS)
        self.assertEqual(self.aluno.vidas_atualizadas_em, hoje)

    def test_player_with_no_lives_cannot_start_a_session(self):
        self.aluno.vidas = 0
        self.aluno.save(update_fields=["vidas"])
        SessaoJogo.objects.filter(pk=self.sessao.pk).delete()

        response = self.client.get(reverse("jogo:quiz", args=[self.disciplina.id]))

        self.assertContains(response, "Suas vidas acabaram")
        self.assertFalse(SessaoJogo.objects.filter(aluno=self.aluno).exists())

    def test_profile_displays_current_progress(self):
        self.sessao.data_fim = timezone.now()
        self.sessao.save(update_fields=["data_fim"])
        RespostaAluno.objects.create(
            sessao=self.sessao,
            questao=self.questao,
            resposta_escolhida="a",
            correta=True,
            tempo_resposta=3,
        )

        response = self.client.get(reverse("jogo:perfil"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_respostas"], 1)
        self.assertEqual(response.context["total_acertos"], 1)
        self.assertEqual(response.context["aproveitamento"], 100)
        self.assertEqual(response.context["missoes_concluidas"], 1)

    def test_subject_board_displays_question_progress(self):
        response = self.client.get(reverse("jogo:tabuleiro"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Matemática")
        self.assertContains(response, "0 de 1 questões")
        self.assertContains(response, "0%")

    def test_dashboard_renders_learning_progress(self):
        response = self.client.get(reverse("jogo:inicio"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Continue estudando")
        self.assertContains(response, "Matemática")
        self.assertContains(response, "0%")

    def test_streak_continues_on_consecutive_days_and_resets_after_a_gap(self):
        primeiro_dia = timezone.localdate()
        with patch("jogo.models.timezone.localdate", return_value=primeiro_dia):
            self.aluno.registrar_dia_ativo()
        with patch("jogo.models.timezone.localdate", return_value=primeiro_dia + timedelta(days=1)):
            self.aluno.registrar_dia_ativo()
        self.assertEqual(self.aluno.dias_seguidos, 2)

        with patch("jogo.models.timezone.localdate", return_value=primeiro_dia + timedelta(days=3)):
            self.aluno.registrar_dia_ativo()
        self.assertEqual(self.aluno.dias_seguidos, 1)
        self.assertEqual(self.aluno.maior_streak, 2)


class KnowledgeTrailTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="aluno-trilha")
        self.aluno = Aluno.objects.create(
            usuario=self.user,
            matricula="TRILHA-001",
            vidas_atualizadas_em=timezone.localdate(),
        )
        self.disciplina = Disciplina.objects.create(nome="Ciências")
        self.conteudo = self.criar_conteudo("Fundamentos", 1)
        self.questoes = [
            Questao.objects.create(
                disciplina=self.disciplina,
                conteudo=self.conteudo,
                enunciado=f"Pergunta {indice + 1}",
                alternativa_a="Correta",
                alternativa_b="Errada",
                alternativa_c="Errada",
                alternativa_d="Errada",
                resposta_correta="a",
                nivel="medio",
                ano_prova=2026,
                edicao_prova="Avaliação da trilha",
            )
            for indice in range(5)
        ]
        self.client.force_login(self.user)

    def criar_conteudo(self, titulo, ordem, prerequisito=None):
        return Conteudo.objects.create(
            disciplina=self.disciplina,
            titulo=titulo,
            descricao=f"Sobre {titulo}",
            ordem=ordem,
            material_teorico=f"Material de {titulo}",
            exemplos_praticos="Exemplo aplicado.",
            prerequisito=prerequisito,
        )

    def enviar_avaliacao(self, corretas):
        dados = {"acao": "avaliar"}
        for indice, questao in enumerate(self.questoes):
            dados[f"questao_{questao.pk}"] = "a" if indice < corretas else "b"
        return self.client.post(
            reverse("jogo:conteudo", args=[self.conteudo.pk]),
            dados,
        )

    def test_map_filters_status_and_keeps_progress_private_per_student(self):
        outra_etapa = self.criar_conteudo("Aplicações", 2)
        outra_disciplina = Disciplina.objects.create(nome="História")
        conteudo_historia = Conteudo.objects.create(
            disciplina=outra_disciplina,
            titulo="Fontes históricas",
            ordem=1,
            material_teorico="Introdução às fontes históricas.",
            exemplos_praticos="Exemplos de fontes históricas.",
        )
        progresso = ProgressoConteudo.objects.create(
            aluno=self.aluno,
            conteudo=self.conteudo,
            situacao=ProgressoConteudo.Situacao.EM_ANDAMENTO,
            aproveitamento=60,
            tentativas=1,
        )

        response = self.client.get(
            reverse("jogo:mapa_estudos"),
            {"situacao": ProgressoConteudo.Situacao.PENDENTE},
        )
        self.assertContains(response, outra_etapa.titulo)
        self.assertContains(response, conteudo_historia.titulo)
        self.assertNotContains(response, self.conteudo.titulo)
        self.assertEqual(response.context["percentual_geral"], 0)

        response = self.client.get(
            reverse("jogo:mapa_estudos"),
            {"disciplina": outra_disciplina.pk},
        )
        self.assertContains(response, conteudo_historia.titulo)
        self.assertNotContains(response, self.conteudo.titulo)
        self.assertEqual(len(response.context["trilhas"]), 1)

        outro_usuario = User.objects.create(username="outro-aluno")
        outro_aluno = Aluno.objects.create(usuario=outro_usuario, matricula="TRILHA-002")
        self.client.force_login(outro_usuario)
        response = self.client.get(reverse("jogo:mapa_estudos"))

        self.assertContains(response, self.conteudo.titulo)
        self.assertContains(response, "Pendente")
        self.assertFalse(
            ProgressoConteudo.objects.filter(aluno=outro_aluno, conteudo=self.conteudo).exists()
        )
        self.assertEqual(progresso.situacao, ProgressoConteudo.Situacao.EM_ANDAMENTO)

    def test_prerequisite_blocks_content_until_previous_assessment_is_passed(self):
        proximo = self.criar_conteudo("Aplicações", 2, prerequisito=self.conteudo)

        response = self.client.get(reverse("jogo:conteudo", args=[proximo.pk]))

        self.assertRedirects(response, reverse("jogo:mapa_estudos"))
        self.assertFalse(
            ProgressoConteudo.objects.filter(aluno=self.aluno, conteudo=proximo).exists()
        )

    def test_content_prerequisite_must_be_earlier_in_the_same_discipline(self):
        outra_disciplina = Disciplina.objects.create(nome="Geografia")
        prerequisite_outra_disciplina = Conteudo.objects.create(
            disciplina=outra_disciplina,
            titulo="Cartografia",
            ordem=1,
            material_teorico="Material de cartografia.",
            exemplos_praticos="Exemplo de leitura de mapas.",
        )
        conteudo_invalido = Conteudo(
            disciplina=self.disciplina,
            titulo="Aplicações",
            ordem=2,
            material_teorico="Material de aplicações.",
            exemplos_praticos="Exemplo aplicado.",
            prerequisito=prerequisite_outra_disciplina,
        )

        with self.assertRaises(ValidationError):
            conteudo_invalido.full_clean()

    def test_questions_must_be_linked_to_content_from_the_same_discipline(self):
        outra_disciplina = Disciplina.objects.create(nome="Geografia")
        questao = Questao(
            disciplina=outra_disciplina,
            conteudo=self.conteudo,
            enunciado="Questão incompatível",
            alternativa_a="A",
            alternativa_b="B",
            alternativa_c="C",
            alternativa_d="D",
            resposta_correta="a",
            ano_prova=2026,
            edicao_prova="Teste",
        )

        with self.assertRaises(ValidationError) as error:
            questao.full_clean()

        self.assertIn("conteudo", error.exception.message_dict)

    def test_assessment_below_eighty_percent_recommends_revision(self):
        response = self.client.get(reverse("jogo:conteudo", args=[self.conteudo.pk]))
        self.assertContains(response, "Material de Fundamentos")
        self.assertContains(response, "Exemplo aplicado.")
        self.assertContains(response, "Enviar avaliação")

        response = self.enviar_avaliacao(corretas=3)

        self.assertRedirects(response, reverse("jogo:conteudo", args=[self.conteudo.pk]))
        progresso = ProgressoConteudo.objects.get(aluno=self.aluno, conteudo=self.conteudo)
        self.assertEqual(progresso.aproveitamento, 60)
        self.assertEqual(progresso.tentativas, 1)
        self.assertEqual(progresso.situacao, ProgressoConteudo.Situacao.EM_ANDAMENTO)
        response = self.client.get(reverse("jogo:conteudo", args=[self.conteudo.pk]))
        self.assertContains(response, "Vamos reforçar este conteúdo?")

    def test_eighty_percent_completes_content_and_awards_xp_only_once(self):
        self.criar_conteudo("Aplicações", 2)
        self.client.get(reverse("jogo:conteudo", args=[self.conteudo.pk]))

        self.enviar_avaliacao(corretas=4)
        progresso = ProgressoConteudo.objects.get(aluno=self.aluno, conteudo=self.conteudo)
        self.aluno.refresh_from_db()
        self.assertEqual(progresso.aproveitamento, 80)
        self.assertEqual(progresso.tentativas, 1)
        self.assertEqual(progresso.situacao, ProgressoConteudo.Situacao.CONCLUIDO)
        self.assertEqual(self.aluno.pontuacao_total, 95)
        self.assertEqual(Ranking.objects.get(aluno=self.aluno).pontuacao_acumulada, 95)
        mapa = self.client.get(reverse("jogo:mapa_estudos"))
        self.assertEqual(mapa.context["percentual_geral"], 50)
        self.assertEqual(mapa.context["trilhas"][0]["percentual"], 50)

        self.enviar_avaliacao(corretas=5)
        self.aluno.refresh_from_db()
        progresso.refresh_from_db()
        self.assertEqual(progresso.tentativas, 2)
        self.assertEqual(self.aluno.pontuacao_total, 195)

        sessao = SessaoJogo.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
            pontuacao=20,
        )
        self.client.get(reverse("jogo:resultado", args=[sessao.pk]))
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.pontuacao_total, 215)
        self.assertEqual(Ranking.objects.get(aluno=self.aluno).pontuacao_acumulada, 215)

    def test_practice_shows_answers_without_counting_as_an_assessment(self):
        self.client.get(reverse("jogo:conteudo", args=[self.conteudo.pk]))
        dados = {"acao": "praticar"}
        dados.update({f"questao_{questao.pk}": "a" for questao in self.questoes})

        response = self.client.post(
            reverse("jogo:conteudo", args=[self.conteudo.pk]),
            dados,
        )

        self.assertContains(response, "Esta prática não contou como tentativa")
        progresso = ProgressoConteudo.objects.get(aluno=self.aluno, conteudo=self.conteudo)
        self.assertEqual(progresso.tentativas, 0)
        self.assertEqual(progresso.situacao, ProgressoConteudo.Situacao.EM_ANDAMENTO)
        self.assertEqual(self.aluno.pontuacao_total, 0)


class AchievementTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="aluno-conquistas")
        self.aluno = Aluno.objects.create(
            usuario=self.user,
            matricula="CONQUISTA-001",
            vidas_atualizadas_em=timezone.localdate(),
        )
        self.disciplina = Disciplina.objects.create(nome="Matemática")
        self.questao = self.criar_questao("Quanto é 2 + 2?")
        self.sessao = SessaoJogo.objects.create(
            aluno=self.aluno,
            disciplina=self.disciplina,
        )
        self.client.force_login(self.user)
        session = self.client.session
        session["sessao_id"] = self.sessao.pk
        session.save()

    def criar_questao(self, enunciado, conteudo=None):
        return Questao.objects.create(
            disciplina=self.disciplina,
            conteudo=conteudo,
            enunciado=enunciado,
            alternativa_a="Correta",
            alternativa_b="Errada",
            alternativa_c="Errada",
            alternativa_d="Errada",
            resposta_correta="a",
            nivel="medio",
            ano_prova=2026,
            edicao_prova="Teste de conquistas",
        )

    def test_first_answer_unlocks_once_and_awards_xp_to_existing_ranking(self):
        url = reverse("jogo:responder", args=[self.questao.pk])

        response = self.client.post(url, {"resposta": "a"})

        conquista = Conquista.objects.get(codigo="primeiro-passo")
        progresso = ConquistaAluno.objects.get(aluno=self.aluno, conquista=conquista)
        self.assertTrue(progresso.desbloqueada)
        self.assertEqual(progresso.progresso_atual, 1)
        self.assertContains(response, "Conquista desbloqueada: Primeiro passo.")
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.pontuacao_total, 15)
        self.assertEqual(Ranking.objects.get(aluno=self.aluno).pontuacao_acumulada, 15)

        self.client.post(url, {"resposta": "a"})
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.pontuacao_total, 15)
        self.assertEqual(ConquistaAluno.objects.filter(aluno=self.aluno, desbloqueada=True).count(), 1)

    def test_content_assessment_updates_content_and_discipline_achievements(self):
        conteudo = Conteudo.objects.create(
            disciplina=self.disciplina,
            titulo="Aritmética",
            ordem=1,
            material_teorico="Operações básicas.",
        )
        questoes = [
            self.criar_questao(f"Questão {indice}", conteudo=conteudo)
            for indice in range(5)
        ]
        respostas = {"acao": "avaliar"}
        respostas.update({f"questao_{questao.pk}": "a" for questao in questoes})

        response = self.client.post(
            reverse("jogo:conteudo", args=[conteudo.pk]),
            respostas,
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("jogo:conteudo", args=[conteudo.pk]))
        response = self.client.get(reverse("jogo:conteudo", args=[conteudo.pk]))
        progresso = ProgressoConteudo.objects.get(aluno=self.aluno, conteudo=conteudo)
        self.assertEqual(progresso.questoes_respondidas, 5)
        self.assertEqual(progresso.questoes_corretas, 5)
        self.assertEqual(progresso.situacao, ProgressoConteudo.Situacao.CONCLUIDO)
        for codigo in ("primeiro-passo", "especialista"):
            conquista = Conquista.objects.get(codigo=codigo)
            self.assertTrue(
                ConquistaAluno.objects.get(aluno=self.aluno, conquista=conquista).desbloqueada
            )
        self.assertContains(response, "Conquista desbloqueada")
        self.assertEqual(ConquistaAluno.objects.get(
            aluno=self.aluno,
            conquista__codigo="estudioso",
        ).progresso_atual, 1)

    def test_completed_perfect_quiz_unlocks_and_rewards_only_once(self):
        RespostaAluno.objects.create(
            sessao=self.sessao,
            questao=self.questao,
            resposta_escolhida="a",
            correta=True,
            tempo_resposta=2,
        )
        self.sessao.pontuacao = 20
        self.sessao.save(update_fields=["pontuacao"])
        url = reverse("jogo:resultado", args=[self.sessao.pk])

        response = self.client.get(url)

        perfeccionista = Conquista.objects.get(codigo="perfeccionista")
        progresso = ConquistaAluno.objects.get(aluno=self.aluno, conquista=perfeccionista)
        self.assertTrue(progresso.desbloqueada)
        self.assertContains(response, "Conquista desbloqueada: Perfeccionista.")
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.pontuacao_total, 170)

        self.client.get(url)
        self.aluno.refresh_from_db()
        self.assertEqual(self.aluno.pontuacao_total, 170)

    def test_streak_achievement_uses_current_consecutive_days(self):
        primeiro_dia = timezone.localdate()
        for deslocamento in range(3):
            dia = primeiro_dia + timedelta(days=deslocamento)
            with patch("jogo.models.timezone.localdate", return_value=dia):
                self.aluno.refresh_from_db()
                self.aluno.registrar_dia_ativo()
                atualizar_conquistas(
                    self.aluno,
                    [Conquista.Criterio.DIAS_SEGUIDOS],
                )

        em_chamas = Conquista.objects.get(codigo="em-chamas")
        progresso = ConquistaAluno.objects.get(aluno=self.aluno, conquista=em_chamas)
        self.assertTrue(progresso.desbloqueada)
        self.assertEqual(progresso.progresso_atual, 3)

    def test_specialist_requires_at_least_the_configured_percentage(self):
        conteudo = Conteudo.objects.create(
            disciplina=self.disciplina,
            titulo="Revisão",
            ordem=1,
            material_teorico="Revisão.",
            exemplos_praticos="",
        )
        ProgressoConteudo.objects.create(
            aluno=self.aluno,
            conteudo=conteudo,
            questoes_respondidas=200,
            questoes_corretas=179,
        )

        atualizar_conquistas(
            self.aluno,
            [Conquista.Criterio.APROVEITAMENTO_DISCIPLINA],
        )

        conquista = Conquista.objects.get(codigo="especialista")
        progresso = ConquistaAluno.objects.get(aluno=self.aluno, conquista=conquista)
        self.assertEqual(progresso.progresso_atual, 89)
        self.assertFalse(progresso.desbloqueada)

    def test_achievements_page_shows_only_the_current_students_progress(self):
        url = reverse("jogo:responder", args=[self.questao.pk])
        self.client.post(url, {"resposta": "a"})

        outro_usuario = User.objects.create_user(username="outro-conquistas")
        outro_aluno = Aluno.objects.create(
            usuario=outro_usuario,
            matricula="CONQUISTA-002",
        )
        self.client.force_login(outro_usuario)
        response = self.client.get(reverse("jogo:conquistas"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_desbloqueadas"], 0)
        self.assertContains(response, "Primeiro passo")
        self.assertContains(response, "Bloqueada")
        self.assertFalse(ConquistaAluno.objects.filter(aluno=outro_aluno).exists())
        self.assertEqual(
            ConquistaAluno.objects.filter(aluno=self.aluno, desbloqueada=True).count(),
            1,
        )


class QuestionAdminTests(TestCase):
    def test_correct_answer_choices_show_letters_instead_of_answer_text(self):
        admin_user = User.objects.create_superuser(
            username="admin-questoes",
            email="admin@example.com",
            password="admin-password",
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse("admin:jogo_questao_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<option value="a">Alternativa A</option>', html=True)
        self.assertContains(response, '<option value="b">Alternativa B</option>', html=True)
