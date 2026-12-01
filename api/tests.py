from django.contrib.auth.models import User
from django.db import connection
from django.db.models import Q
from django.test.utils import CaptureQueriesContext
from rest_framework import status
from rest_framework.test import APITestCase

from jogo.models import (
    Aluno,
    BloqueioAluno,
    Conquista,
    ConquistaAluno,
    DenunciaPerfil,
    Disciplina,
    Questao,
    RelacionamentoAluno,
    SessaoJogo,
)


class ApiAuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="aluno1",
            password="SenhaSegura123!",
        )
        self.aluno = Aluno.objects.create(
            usuario=self.user,
            matricula="2026001",
            curso="Informática",
        )

    def test_login_retorna_tokens(self):
        response = self.client.post("/api/v1/auth/login/", {
            "username": "aluno1",
            "password": "SenhaSegura123!",
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_invalido(self):
        response = self.client.post("/api/v1/auth/login/", {
            "username": "aluno1",
            "password": "errada",
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_e_logout(self):
        login = self.client.post("/api/v1/auth/login/", {
            "username": "aluno1",
            "password": "SenhaSegura123!",
        })
        refresh = login.data["refresh"]
        renewed = self.client.post("/api/v1/auth/refresh/", {
            "refresh": refresh,
        })
        self.assertEqual(renewed.status_code, status.HTTP_200_OK)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}",
        )
        logout = self.client.post("/api/v1/auth/logout/", {
            "refresh": renewed.data["refresh"],
        })
        self.assertEqual(logout.status_code, status.HTTP_200_OK)

    def test_register_cria_user_e_aluno(self):
        response = self.client.post("/api/v1/auth/register/", {
            "usuario": "aluno_novo",
            "senha": "SenhaSegura123!",
            "confirmar_senha": "SenhaSegura123!",
            "matricula": "2026002",
            "curso": "Automação",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="aluno_novo").exists())
        self.assertTrue(Aluno.objects.filter(matricula="2026002").exists())
        self.assertNotIn("pontuacao_total", response.data)

    def authenticate(self):
        login = self.client.post("/api/v1/auth/login/", {
            "username": "aluno1",
            "password": "SenhaSegura123!",
        })
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}",
        )

    def test_profile_isolado_e_atualiza_curso(self):
        outro = User.objects.create_user("aluno2", password="SenhaSegura123!")
        Aluno.objects.create(usuario=outro, matricula="2026003")
        self.authenticate()

        profile = self.client.get("/api/v1/auth/profile/")
        self.assertEqual(profile.status_code, status.HTTP_200_OK)
        self.assertEqual(profile.data["matricula"], "2026001")

        patch = self.client.patch("/api/v1/auth/profile/", {
            "curso": "Redes",
        })
        self.assertEqual(patch.status_code, status.HTTP_200_OK)
        self.aluno.refresh_from_db()
        outro.aluno.refresh_from_db()
        self.assertEqual(self.aluno.curso, "Redes")
        self.assertEqual(outro.aluno.curso, "")


class ApiQuizTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="quiz_user",
            password="SenhaSegura123!",
        )
        self.aluno = Aluno.objects.create(
            usuario=self.user,
            matricula="QUIZ001",
        )
        self.outro_user = User.objects.create_user(
            username="outro",
            password="SenhaSegura123!",
        )
        Aluno.objects.create(usuario=self.outro_user, matricula="OUTRO001")
        self.disciplina = Disciplina.objects.create(nome="Matemática")
        self.questao = Questao.objects.create(
            disciplina=self.disciplina,
            enunciado="Quanto é 2 + 2?",
            alternativa_a="3",
            alternativa_b="4",
            alternativa_c="5",
            alternativa_d="6",
            resposta_correta="b",
            nivel="medio",
            ano_prova=2026,
            edicao_prova="Teste",
        )

        login = self.client.post("/api/v1/auth/login/", {
            "username": "quiz_user",
            "password": "SenhaSegura123!",
        })
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}",
        )

    def test_inicio_e_resposta_corretamente(self):
        inicio = self.client.post("/api/v1/quiz/iniciar/", {
            "disciplina_id": self.disciplina.id,
        })
        self.assertEqual(inicio.status_code, status.HTTP_201_CREATED)
        sessao_id = inicio.data["id"]
        self.assertNotIn("resposta_correta", inicio.data["questao"])

        resposta = self.client.post(
            f"/api/v1/quiz/{sessao_id}/responder/",
            {
                "questao_id": self.questao.id,
                "alternativa": "b",
                "tempo_resposta": 3.2,
            },
        )
        self.assertEqual(resposta.status_code, status.HTTP_200_OK)
        self.assertTrue(resposta.data["correta"])
        self.assertEqual(resposta.data["pontuacao_sessao"], 20)

        duplicada = self.client.post(
            f"/api/v1/quiz/{sessao_id}/responder/",
            {
                "questao_id": self.questao.id,
                "alternativa": "b",
                "tempo_resposta": 1,
            },
        )
        self.assertEqual(duplicada.status_code, status.HTTP_409_CONFLICT)

        resultado = self.client.get(
            f"/api/v1/quiz/{sessao_id}/resultado/",
        )
        self.assertEqual(resultado.status_code, status.HTTP_200_OK)
        self.assertEqual(resultado.data["acertos"], 1)

    def test_sessao_avanca_sem_repetir_questoes_e_informa_progresso(self):
        questoes = [
            Questao.objects.create(
                disciplina=self.disciplina,
                enunciado=f"Questão {index}",
                alternativa_a="A",
                alternativa_b="B",
                alternativa_c="C",
                alternativa_d="D",
                resposta_correta="b",
                nivel="medio",
                ano_prova=2026,
                edicao_prova="Teste",
            )
            for index in range(6)
        ]

        inicio = self.client.post("/api/v1/quiz/iniciar/", {
            "disciplina_id": self.disciplina.id,
        })
        self.assertEqual(inicio.data["total_questoes"], 7)
        self.assertEqual(inicio.data["respondidas"], 0)
        sessao_id = inicio.data["id"]
        recebidas = set()
        resposta_atual = inicio.data

        while resposta_atual["questao"] is not None:
            questao_id = resposta_atual["questao"]["id"]
            self.assertNotIn(questao_id, recebidas)
            self.assertIn(
                questao_id,
                {self.questao.id, *(questao.id for questao in questoes)},
            )
            recebidas.add(questao_id)

            resposta = self.client.post(
                f"/api/v1/quiz/{sessao_id}/responder/",
                {
                    "questao_id": questao_id,
                    "alternativa": "b",
                    "tempo_resposta": 1,
                },
            )
            self.assertEqual(resposta.status_code, status.HTTP_200_OK)
            resposta_atual = self.client.get(
                f"/api/v1/quiz/{sessao_id}/",
            ).data
            self.assertEqual(resposta_atual["respondidas"], len(recebidas))
            self.assertEqual(resposta_atual["total_questoes"], 7)

        self.assertEqual(len(recebidas), 7)

        resultado = self.client.get(
            f"/api/v1/quiz/{sessao_id}/resultado/",
        )
        self.assertEqual(resultado.status_code, status.HTTP_200_OK)
        self.assertEqual(resultado.data["total"], 7)

    def test_novas_sessoes_variem_a_selecao_inicial_de_questoes(self):
        for index in range(9):
            Questao.objects.create(
                disciplina=self.disciplina,
                enunciado=f"Questão aleatória {index}",
                alternativa_a="A",
                alternativa_b="B",
                alternativa_c="C",
                alternativa_d="D",
                resposta_correta="b",
                nivel="medio",
                ano_prova=2026,
                edicao_prova="Teste",
            )

        sessoes = set()
        questoes_iniciais = set()
        for _ in range(10):
            inicio = self.client.post("/api/v1/quiz/iniciar/", {
                "disciplina_id": self.disciplina.id,
            })
            self.assertEqual(inicio.status_code, status.HTTP_201_CREATED)
            sessoes.add(inicio.data["id"])
            questoes_iniciais.add(inicio.data["questao"]["id"])

            resultado = self.client.get(
                f"/api/v1/quiz/{inicio.data['id']}/resultado/",
            )
            self.assertEqual(resultado.status_code, status.HTTP_200_OK)

        self.assertEqual(len(sessoes), 10)
        self.assertGreater(len(questoes_iniciais), 1)

    def test_aluno_nao_consulta_sessao_de_outro_aluno(self):
        sessao = SessaoJogo.objects.create(
            aluno=self.outro_user.aluno,
            disciplina=self.disciplina,
        )
        response = self.client.get(f"/api/v1/quiz/{sessao.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_disciplina_publica_requer_autenticacao(self):
        self.client.credentials()
        response = self.client.get("/api/v1/disciplinas/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ApiCommunityTests(APITestCase):
    def setUp(self):
        self.viewer_user = User.objects.create_user(
            username="viewer",
            password="SenhaSegura123!",
        )
        self.viewer = Aluno.objects.create(
            usuario=self.viewer_user,
            matricula="COMM001",
        )
        self.public_user = User.objects.create_user(
            username="student_public",
            password="SenhaSegura123!",
            first_name="Nome legal que não deve vazar",
            email="private@example.com",
        )
        self.public_student = Aluno.objects.create(
            usuario=self.public_user,
            matricula="COMM002",
            curso="Curso privado",
            nome_publico="Estudante",
            perfil_publico=True,
            estatisticas_publicas=True,
            conquistas_publicas=True,
            pontuacao_total=1200,
        )
        self.private_user = User.objects.create_user(
            username="student_private",
            password="SenhaSegura123!",
        )
        self.private_student = Aluno.objects.create(
            usuario=self.private_user,
            matricula="COMM003",
            nome_publico="Perfil fechado",
        )
        login = self.client.post("/api/v1/auth/login/", {
            "username": "viewer",
            "password": "SenhaSegura123!",
        })
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}",
        )

    def test_community_requires_authentication(self):
        self.client.credentials()
        response = self.client.get("/api/v1/community/students/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_student_list_search_and_public_payload_never_contains_pii(self):
        response = self.client.get(
            "/api/v1/community/students/?search=student_public",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        payload = response.data["results"][0]
        self.assertEqual(payload["nome"], "Estudante")
        self.assertEqual(payload["usuario"], "student_public")
        self.assertEqual(payload["estatisticas"]["pontuacao"], 1200)
        for field in ("matricula", "email", "telefone", "curso", "first_name"):
            self.assertNotIn(field, payload)

        private_search = self.client.get(
            "/api/v1/community/students/?search=student_private",
        )
        self.assertEqual(private_search.data["results"], [])

    def test_student_list_database_queries_are_bounded_by_page_size(self):
        for index in range(19):
            user = User.objects.create_user(username=f"community_{index}")
            Aluno.objects.create(
                usuario=user,
                matricula=f"COMM{index + 10:03}",
                perfil_publico=True,
                estatisticas_publicas=True,
                conquistas_publicas=True,
            )

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(
                "/api/v1/community/students/?page_size=50",
            )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 20)
        self.assertLessEqual(len(queries), 12)

    def test_private_profile_is_not_visible_and_owner_controls_preferences(self):
        hidden = self.client.get(
            f"/api/v1/community/students/{self.private_student.pk}/",
        )
        self.assertEqual(hidden.status_code, status.HTTP_404_NOT_FOUND)

        preferences = self.client.get("/api/v1/community/privacy/")
        self.assertEqual(preferences.status_code, status.HTTP_200_OK)
        self.assertFalse(preferences.data["perfil_publico"])
        self.assertFalse(preferences.data["estatisticas_publicas"])
        self.assertFalse(preferences.data["conquistas_publicas"])

        updated = self.client.patch("/api/v1/community/privacy/", {
            "nome_publico": "Minha identidade",
            "perfil_publico": True,
            "estatisticas_publicas": True,
        })
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.viewer.refresh_from_db()
        self.assertEqual(self.viewer.nome_publico, "Minha identidade")
        self.assertTrue(self.viewer.perfil_publico)
        self.assertFalse(self.viewer.conquistas_publicas)

    def test_public_profile_obeys_individual_stats_and_achievement_preferences(self):
        achievement = Conquista.objects.create(
            codigo="comunidade_teste",
            nome="Primeira conquista",
            descricao="Descrição pública",
            categoria=Conquista.Categoria.ESTUDO,
            criterio=Conquista.Criterio.QUESTOES_RESPONDIDAS,
        )
        ConquistaAluno.objects.create(
            aluno=self.public_student,
            conquista=achievement,
            desbloqueada=True,
        )

        response = self.client.get(
            f"/api/v1/community/students/{self.public_student.pk}/",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["conquistas"]), 1)
        self.assertEqual(
            response.data["conquistas"][0]["nome"],
            "Primeira conquista",
        )

        self.public_student.estatisticas_publicas = False
        self.public_student.conquistas_publicas = False
        self.public_student.save(
            update_fields=["estatisticas_publicas", "conquistas_publicas"],
        )
        hidden_data = self.client.get(
            f"/api/v1/community/students/{self.public_student.pk}/",
        )
        self.assertIsNone(hidden_data.data["estatisticas"])
        self.assertEqual(hidden_data.data["conquistas"], [])

    def test_follow_lists_unfollow_and_block(self):
        self.viewer.perfil_publico = True
        self.viewer.save(update_fields=["perfil_publico"])
        self.public_student.estatisticas_publicas = False
        self.public_student.save(update_fields=["estatisticas_publicas"])
        follow = self.client.post(
            f"/api/v1/community/students/{self.public_student.pk}/follow/",
        )
        self.assertEqual(follow.status_code, status.HTTP_201_CREATED)
        self.assertTrue(follow.data["segue"])
        self.assertTrue(
            RelacionamentoAluno.objects.filter(
                seguidor=self.viewer,
                seguido=self.public_student,
            ).exists(),
        )

        followers = self.client.get(
            f"/api/v1/community/students/{self.public_student.pk}/followers/",
        )
        self.assertEqual(followers.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [student["id"] for student in followers.data["results"]],
            [self.viewer.pk],
        )
        unfollow = self.client.delete(
            f"/api/v1/community/students/{self.public_student.pk}/follow/",
        )
        self.assertEqual(unfollow.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(
            RelacionamentoAluno.objects.filter(
                seguidor=self.viewer,
                seguido=self.public_student,
            ).exists(),
        )

        self.client.post(
            f"/api/v1/community/students/{self.public_student.pk}/follow/",
        )
        blocked = self.client.post(
            f"/api/v1/community/students/{self.public_student.pk}/block/",
        )
        self.assertEqual(blocked.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            BloqueioAluno.objects.filter(
                bloqueador=self.viewer,
                bloqueado=self.public_student,
            ).exists(),
        )
        blocked_list = self.client.get("/api/v1/community/blocked/")
        self.assertEqual(blocked_list.status_code, status.HTTP_200_OK)
        self.assertEqual(
            blocked_list.data["results"][0]["id"],
            self.public_student.pk,
        )
        self.assertIsNone(
            blocked_list.data["results"][0]["estatisticas"],
        )
        self.assertFalse(
            RelacionamentoAluno.objects.filter(
                Q(seguidor=self.viewer, seguido=self.public_student)
                | Q(seguidor=self.public_student, seguido=self.viewer),
            ).exists(),
        )
        hidden_after_block = self.client.get(
            f"/api/v1/community/students/{self.public_student.pk}/",
        )
        self.assertEqual(hidden_after_block.status_code, status.HTTP_404_NOT_FOUND)

        unblocked = self.client.delete(
            f"/api/v1/community/students/{self.public_student.pk}/block/",
        )
        self.assertEqual(unblocked.status_code, status.HTTP_204_NO_CONTENT)
        visible_after_unblock = self.client.get(
            f"/api/v1/community/students/{self.public_student.pk}/",
        )
        self.assertEqual(visible_after_unblock.status_code, status.HTTP_200_OK)

    def test_report_stores_moderation_record_without_returning_private_data(self):
        response = self.client.post(
            f"/api/v1/community/students/{self.public_student.pk}/report/",
            {"motivo": "spam", "detalhes": "Conteúdo repetitivo"},
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        report = DenunciaPerfil.objects.get()
        self.assertEqual(report.denunciante, self.viewer)
        self.assertEqual(report.denunciado, self.public_student)
        self.assertEqual(report.motivo, DenunciaPerfil.Motivo.SPAM)
        self.assertNotIn("matricula", response.data)
