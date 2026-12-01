from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView

from .views.auth_views import LoginView, LogoutView, RegisterView, ProfileView
from .views.disciplina_views import DisciplinaListView, DisciplinaDetailView
from .views.trilha_views import TrilhaListView, TrilhaDetailView
from .views.questao_views import QuestaoListView
from .views.quiz_views import QuizIniciarView, QuizDetailView, QuizResponderView, QuizResultadoView
from .views.meta_views import MetaListView
from .views.ranking_views import RankingListView, MinhaPosicaoView
from .views.desempenho_views import DesempenhoView
from .views.conquista_views import ConquistaListView
from .views.community_views import (
    CommunityBlockView,
    CommunityBlockedStudentsView,
    CommunityFollowView,
    CommunityPrivacyView,
    CommunityProfileView,
    CommunityRelationsView,
    CommunityReportView,
    CommunityStudentsView,
)

urlpatterns = [
    path("auth/login/", LoginView.as_view(), name="api_login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="api_refresh"),
    path("auth/register/", RegisterView.as_view(), name="api_register"),
    path("auth/profile/", ProfileView.as_view(), name="api_profile"),
    path("auth/logout/", LogoutView.as_view(), name="api_logout"),
    path("disciplinas/", DisciplinaListView.as_view(), name="api_disciplinas"),
    path("disciplinas/<int:pk>/", DisciplinaDetailView.as_view(), name="api_disciplina"),
    path("trilhas/", TrilhaListView.as_view(), name="api_trilhas"),
    path("trilhas/<int:pk>/", TrilhaDetailView.as_view(), name="api_trilha"),
    path("questoes/", QuestaoListView.as_view(), name="api_questoes"),
    path("quiz/iniciar/", QuizIniciarView.as_view(), name="api_quiz_iniciar"),
    path("quiz/<int:pk>/", QuizDetailView.as_view(), name="api_quiz"),
    path("quiz/<int:pk>/responder/", QuizResponderView.as_view(), name="api_quiz_responder"),
    path("quiz/<int:pk>/resultado/", QuizResultadoView.as_view(), name="api_quiz_resultado"),
    path("metas/", MetaListView.as_view(), name="api_metas"),
    path("ranking/", RankingListView.as_view(), name="api_ranking"),
    path("ranking/minha-posicao/", MinhaPosicaoView.as_view(), name="api_minha_posicao"),
    path("desempenho/", DesempenhoView.as_view(), name="api_desempenho"),
    path("conquistas/", ConquistaListView.as_view(), name="api_conquistas"),
    path("community/students/", CommunityStudentsView.as_view(), name="api_community_students"),
    path("community/students/<int:pk>/", CommunityProfileView.as_view(), name="api_community_profile"),
    path("community/students/<int:pk>/follow/", CommunityFollowView.as_view(), name="api_community_follow"),
    path("community/students/<int:pk>/block/", CommunityBlockView.as_view(), name="api_community_block"),
    path("community/students/<int:pk>/report/", CommunityReportView.as_view(), name="api_community_report"),
    path("community/blocked/", CommunityBlockedStudentsView.as_view(), name="api_community_blocked"),
    path(
        "community/students/<int:pk>/<str:relation>/",
        CommunityRelationsView.as_view(),
        name="api_community_relations",
    ),
    path("community/privacy/", CommunityPrivacyView.as_view(), name="api_community_privacy"),
    path("schema/", SpectacularAPIView.as_view(), name="api_schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="api_schema"), name="api_docs"),
]
