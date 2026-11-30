from django.contrib.auth import authenticate
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from jogo.models import Aluno
from ..serializers import EmptySerializer, ProfileSerializer, RegisterSerializer


class LoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    def post(self, request):
        username = str(request.data.get("username", request.data.get("usuario", ""))).strip()
        password = str(request.data.get("password", request.data.get("senha", "")))
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            return Response(
                {"detail": "Usuário ou senha inválidos."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        refresh = RefreshToken.for_user(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(user, context={"request": request}).data,
        })


class RegisterView(APIView):
    permission_classes = [AllowAny]
    serializer_class = EmptySerializer

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": ProfileSerializer(user, context={"request": request}).data,
        }, status=status.HTTP_201_CREATED)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer

    def get(self, request):
        aluno = Aluno.objects.filter(usuario=request.user).first()
        if aluno:
            aluno.atualizar_vidas()
        return Response(ProfileSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        aluno = Aluno.objects.filter(usuario=request.user).first()
        if aluno is None:
            return Response(
                {"detail": "Perfil de aluno não encontrado."},
                status=status.HTTP_404_NOT_FOUND,
            )
        serializer = ProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = EmptySerializer

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"refresh": "Informe o refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh_token).blacklist()
        except Exception:
            return Response(
                {"detail": "Refresh token inválido."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Sessão encerrada."})
