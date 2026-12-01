from django.db.models import Count, Prefetch, Q, prefetch_related_objects
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from jogo.models import (
    Aluno,
    BloqueioAluno,
    ConquistaAluno,
    DenunciaPerfil,
    RelacionamentoAluno,
    RespostaAluno,
    SessaoJogo,
)
from ..serializers import PrivacyPreferencesSerializer, ProfileReportSerializer


class CommunityPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 50


def _is_blocked(first, second):
    return BloqueioAluno.objects.filter(
        Q(bloqueador=first, bloqueado=second)
        | Q(bloqueador=second, bloqueado=first)
    ).exists()


def _public_achievements(aluno):
    achievements = getattr(aluno, "_community_public_achievements", None)
    if achievements is None:
        achievements = ConquistaAluno.objects.filter(
            aluno=aluno,
            desbloqueada=True,
            conquista__ativa=True,
        ).select_related("conquista").order_by(
            "conquista__categoria",
            "conquista__nome",
        )
    return [
        {
            "codigo": item.conquista.codigo,
            "nome": item.conquista.nome,
            "descricao": item.conquista.descricao,
            "icone": item.conquista.icone,
            "categoria": item.conquista.categoria,
        }
        for item in achievements
    ]


def _profile_data(aluno, viewer, batch=None):
    is_self = aluno.pk == viewer.pk
    stats_visible = is_self or aluno.estatisticas_publicas
    achievements_visible = is_self or aluno.conquistas_publicas
    if batch is None:
        follows = (
            False
            if is_self
            else RelacionamentoAluno.objects.filter(
                seguidor=viewer,
                seguido=aluno,
            ).exists()
        )
        followers = RelacionamentoAluno.objects.filter(seguido=aluno).count()
        following = RelacionamentoAluno.objects.filter(seguidor=aluno).count()
    else:
        follows = not is_self and aluno.pk in batch["follows"]
        followers = batch["followers"].get(aluno.pk, 0)
        following = batch["following"].get(aluno.pk, 0)

    stats = None
    if stats_visible:
        if batch is None:
            answer_stats = RespostaAluno.objects.filter(
                sessao__aluno=aluno,
            ).aggregate(
                total=Count("pk"),
                correct=Count("pk", filter=Q(correta=True)),
            )
            total = answer_stats["total"]
            correct = answer_stats["correct"]
            completed_sessions = SessaoJogo.objects.filter(
                aluno=aluno,
                data_fim__isnull=False,
            ).count()
        else:
            total, correct = batch["answers"].get(aluno.pk, (0, 0))
            completed_sessions = batch["sessions"].get(aluno.pk, 0)
        stats = {
            "pontuacao": aluno.pontuacao_total,
            "nivel": aluno.pontuacao_total // 500 + 1,
            "questoes_respondidas": total,
            "aproveitamento": (
                round(correct * 100 / total, 1) if total else 0
            ),
            "dias_seguidos": aluno.streak_atual,
            "sessoes_concluidas": completed_sessions,
        }

    return {
        "id": aluno.pk,
        "nome": aluno.nome_publico.strip() or aluno.usuario.username,
        "usuario": aluno.usuario.username,
        "perfil_publico": aluno.perfil_publico,
        "is_self": is_self,
        "segue": follows,
        "seguidores": followers,
        "seguindo": following,
        "estatisticas_visiveis": stats_visible,
        "estatisticas": stats,
        "conquistas_visiveis": achievements_visible,
        "conquistas": (
            _public_achievements(aluno) if achievements_visible else []
        ),
    }


def _visible_students(viewer):
    return (
        Aluno.objects.filter(
            perfil_publico=True,
            usuario__is_active=True,
        )
        .exclude(usuario=viewer.usuario)
        .exclude(
            Q(bloqueios_enviados__bloqueado=viewer)
            | Q(bloqueios_recebidos__bloqueador=viewer)
        )
        .select_related("usuario")
        .distinct()
    )


def _list_students(request, queryset, viewer):
    paginator = CommunityPagination()
    page = paginator.paginate_queryset(queryset, request)
    students = list(page)
    student_ids = [student.pk for student in students]
    profile_batch = {
        "follows": set(
            RelacionamentoAluno.objects.filter(
                seguidor=viewer,
                seguido_id__in=student_ids,
            ).values_list("seguido_id", flat=True),
        ),
        "followers": {},
        "following": {},
        "answers": {},
        "sessions": {},
    }
    if student_ids:
        profile_batch["followers"] = {
            row["seguido_id"]: row["total"]
            for row in RelacionamentoAluno.objects.filter(
                seguido_id__in=student_ids,
            ).values("seguido_id").annotate(total=Count("pk"))
        }
        profile_batch["following"] = {
            row["seguidor_id"]: row["total"]
            for row in RelacionamentoAluno.objects.filter(
                seguidor_id__in=student_ids,
            ).values("seguidor_id").annotate(total=Count("pk"))
        }

    stats_ids = [
        student.pk
        for student in students
        if student.pk == viewer.pk or student.estatisticas_publicas
    ]
    if stats_ids:
        profile_batch["answers"] = {
            row["sessao__aluno_id"]: (row["total"], row["correct"])
            for row in RespostaAluno.objects.filter(
                sessao__aluno_id__in=stats_ids,
            ).values("sessao__aluno_id").annotate(
                total=Count("pk"),
                correct=Count("pk", filter=Q(correta=True)),
            )
        }
        profile_batch["sessions"] = {
            row["aluno_id"]: row["total"]
            for row in SessaoJogo.objects.filter(
                aluno_id__in=stats_ids,
                data_fim__isnull=False,
            ).values("aluno_id").annotate(total=Count("pk"))
        }

    achievement_ids = [
        student.pk
        for student in students
        if student.pk == viewer.pk or student.conquistas_publicas
    ]
    if achievement_ids:
        prefetch_related_objects(
            students,
            Prefetch(
                "conquistas",
                queryset=ConquistaAluno.objects.filter(
                    aluno_id__in=achievement_ids,
                    desbloqueada=True,
                    conquista__ativa=True,
                ).select_related("conquista").order_by(
                    "conquista__categoria",
                    "conquista__nome",
                ),
                to_attr="_community_public_achievements",
            ),
        )

    results = [
        _profile_data(student, viewer, profile_batch)
        for student in students
    ]
    return paginator.get_paginated_response(results)


def _accessible_profile(viewer, pk):
    target = get_object_or_404(
        Aluno.objects.select_related("usuario"),
        pk=pk,
        usuario__is_active=True,
    )
    if target.pk != viewer.pk:
        if not target.perfil_publico or _is_blocked(viewer, target):
            return None
    return target


class CommunityStudentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        students = _visible_students(viewer)
        search = request.query_params.get("search", "").strip()
        if search:
            students = students.filter(
                Q(usuario__username__icontains=search)
                | Q(nome_publico__icontains=search)
            )
        students = students.order_by("nome_publico", "usuario__username")
        return _list_students(request, students, viewer)


class CommunityProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        target = _accessible_profile(viewer, pk)
        if target is None:
            return Response(
                {"detail": "Perfil não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(_profile_data(target, viewer))


class CommunityRelationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk, relation):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        if relation not in {"followers", "following"}:
            return Response(
                {"detail": "Relação não encontrada."},
                status=status.HTTP_404_NOT_FOUND,
            )
        target = _accessible_profile(viewer, pk)
        if target is None:
            return Response(
                {"detail": "Perfil não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if relation == "followers":
            relationships = RelacionamentoAluno.objects.filter(seguido=target)
            students = Aluno.objects.filter(
                pk__in=relationships.values("seguidor_id"),
                perfil_publico=True,
                usuario__is_active=True,
            )
        else:
            relationships = RelacionamentoAluno.objects.filter(seguidor=target)
            students = Aluno.objects.filter(
                pk__in=relationships.values("seguido_id"),
                perfil_publico=True,
                usuario__is_active=True,
            )

        students = (
            students.exclude(
                Q(bloqueios_enviados__bloqueado=viewer)
                | Q(bloqueios_recebidos__bloqueador=viewer)
            )
            .select_related("usuario")
            .distinct()
            .order_by("nome_publico", "usuario__username")
        )
        return _list_students(request, students, viewer)


class CommunityFollowView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        target = get_object_or_404(
            Aluno.objects.select_related("usuario"),
            pk=pk,
            perfil_publico=True,
            usuario__is_active=True,
        )
        if target.pk == viewer.pk:
            return Response(
                {"detail": "Não é possível seguir o próprio perfil."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if _is_blocked(viewer, target):
            return Response(
                {"detail": "Ação indisponível."},
                status=status.HTTP_404_NOT_FOUND,
            )
        _, created = RelacionamentoAluno.objects.get_or_create(
            seguidor=viewer,
            seguido=target,
        )
        return Response(
            _profile_data(target, viewer),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        target = get_object_or_404(Aluno, pk=pk, usuario__is_active=True)
        if target.pk == viewer.pk:
            return Response(
                {"detail": "Não é possível deixar de seguir o próprio perfil."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        RelacionamentoAluno.objects.filter(
            seguidor=viewer,
            seguido=target,
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CommunityPrivacyView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PrivacyPreferencesSerializer

    def get(self, request):
        aluno = get_object_or_404(Aluno, usuario=request.user)
        return Response(PrivacyPreferencesSerializer(aluno).data)

    def patch(self, request):
        aluno = get_object_or_404(Aluno, usuario=request.user)
        serializer = PrivacyPreferencesSerializer(
            aluno,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class CommunityBlockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        target = get_object_or_404(
            Aluno,
            pk=pk,
            usuario__is_active=True,
        )
        if target.pk == viewer.pk:
            return Response(
                {"detail": "Não é possível bloquear o próprio perfil."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _, created = BloqueioAluno.objects.get_or_create(
            bloqueador=viewer,
            bloqueado=target,
        )
        RelacionamentoAluno.objects.filter(
            Q(seguidor=viewer, seguido=target)
            | Q(seguidor=target, seguido=viewer)
        ).delete()
        return Response(
            {"bloqueado": True},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    def delete(self, request, pk):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        BloqueioAluno.objects.filter(
            bloqueador=viewer,
            bloqueado_id=pk,
        ).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CommunityBlockedStudentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        viewer = get_object_or_404(Aluno, usuario=request.user)
        blocked = Aluno.objects.filter(
            bloqueios_recebidos__bloqueador=viewer,
        ).select_related("usuario").order_by("nome_publico", "usuario__username")
        paginator = CommunityPagination()
        page = paginator.paginate_queryset(blocked, request)
        results = [
            {
                "id": student.pk,
                "nome": student.nome_publico.strip() or student.usuario.username,
                "usuario": student.usuario.username,
                "is_self": False,
                "segue": False,
                "seguidores": 0,
                "seguindo": 0,
                "estatisticas_visiveis": False,
                "estatisticas": None,
                "conquistas_visiveis": False,
                "conquistas": [],
            }
            for student in page
        ]
        return paginator.get_paginated_response(results)


class CommunityReportView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileReportSerializer

    def post(self, request, pk):
        reporter = get_object_or_404(Aluno, usuario=request.user)
        reported = get_object_or_404(
            Aluno,
            pk=pk,
            usuario__is_active=True,
        )
        if reported.pk == reporter.pk:
            return Response(
                {"detail": "Não é possível denunciar o próprio perfil."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ProfileReportSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        DenunciaPerfil.objects.create(
            denunciante=reporter,
            denunciado=reported,
            **serializer.validated_data,
        )
        return Response(
            {"detail": "Denúncia recebida para análise."},
            status=status.HTTP_201_CREATED,
        )
