from django.urls import path
from . import views

app_name = 'jogo'

urlpatterns = [
    path('', views.login_view, name='login'),
    path('inicio/', views.inicio, name='inicio'),
    path('tabuleiro/', views.tabuleiro, name='tabuleiro'),
    path('mapa-de-estudos/', views.mapa_estudos, name='mapa_estudos'),
    path('conquistas/', views.conquistas, name='conquistas'),
    path('conteudo/<int:conteudo_id>/', views.conteudo, name='conteudo'),
    path('quiz/<int:disciplina_id>/', views.quiz, name='quiz'),
    path('responder/<int:questao_id>/', views.responder, name='responder'),
    path('resultado/<int:sessao_id>/', views.resultado, name='resultado'),
    path('ranking/', views.ranking, name='ranking'),
    path('desempenho/', views.desempenho, name='desempenho'),
    path('perfil/', views.perfil, name='perfil'),
    path('metas/', views.metas, name='metas'),
    path('logout/', views.logout_view, name='logout'),
]