from django.test import TestCase
from django.contrib.auth.models import User
from django.urls import reverse

from jogo.models import Aluno


class CadastroTests(TestCase):
    def dados_cadastro(self, **overrides):
        dados = {
            "usuario": "novo-aluno",
            "matricula": "20261234",
            "curso": "Informática",
            "senha": "senha-segura-123",
            "confirmar_senha": "senha-segura-123",
        }
        dados.update(overrides)
        return dados

    def test_successful_registration_shows_green_confirmation_on_login(self):
        response = self.client.post(
            reverse("cadastro:cadastro"),
            self.dados_cadastro(),
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("jogo:login"))
        self.assertTrue(User.objects.filter(username="novo-aluno").exists())
        self.assertTrue(Aluno.objects.filter(matricula="20261234").exists())

        response = self.client.get(reverse("jogo:login"))

        self.assertContains(response, "auth-success")
        self.assertContains(response, "Cadastro realizado com sucesso!")
        self.assertNotContains(response, "auth-error")

    def test_existing_username_is_reported_without_trying_to_create_again(self):
        User.objects.create_user(username="aluno-existente", password="senha-antiga")

        response = self.client.post(
            reverse("cadastro:cadastro"),
            self.dados_cadastro(usuario="aluno-existente"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esse nome de usuário já está em uso.")
        self.assertEqual(User.objects.filter(username__iexact="aluno-existente").count(), 1)

    def test_username_comparison_ignores_case(self):
        User.objects.create_user(username="Aluno-Existente", password="senha-antiga")

        response = self.client.post(
            reverse("cadastro:cadastro"),
            self.dados_cadastro(usuario="aluno-existente"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Esse nome de usuário já está em uso.")
        self.assertEqual(User.objects.count(), 1)
