from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APITestCase

from jogo.models import (
    Aluno,
    Disciplina,
    Questao,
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
