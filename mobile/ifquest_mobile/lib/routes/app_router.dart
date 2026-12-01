import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';
import 'package:flutter/widgets.dart';

import '../models/community.dart';
import '../screens/common/placeholder_screen.dart';
import '../screens/splash/splash_screen.dart';
import '../screens/login/login_screen.dart';
import '../screens/cadastro/cadastro_screen.dart';
import '../screens/home/home_screen.dart';
import '../screens/disciplinas/disciplinas_screen.dart';
import '../screens/trilhas/trilhas_screen.dart';
import '../screens/quiz/quiz_screen.dart';
import '../screens/resultado/resultado_screen.dart';
import '../screens/ranking/ranking_screen.dart';
import '../screens/perfil/perfil_screen.dart';
import '../screens/desempenho/desempenho_screen.dart';
import '../screens/metas/metas_screen.dart';
import '../screens/conquistas/conquistas_screen.dart';
import '../screens/community/community_profile_screen.dart';
import '../screens/community/community_screen.dart';
import '../screens/community/community_blocked_screen.dart';
import '../providers/auth_provider.dart';

GoRouter createAppRouter(BuildContext context) {
  final auth = context.read<AuthProvider>();
  return GoRouter(
    initialLocation: '/splash',
    refreshListenable: auth,
    redirect: (context, state) {
      final location = state.uri.path;
      if (auth.isCheckingSession) {
        return location == '/splash' ? null : '/splash';
      }
      final isPublic =
          location == '/login' ||
          location == '/cadastro' ||
          location == '/splash';
      if (!auth.isAuthenticated && !isPublic) {
        return '/login';
      }
      if (auth.isAuthenticated &&
          (location == '/login' || location == '/cadastro')) {
        return '/home';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/splash',
        builder: (context, state) => const SplashScreen(),
      ),
      GoRoute(path: '/login', builder: (context, state) => const LoginScreen()),
      GoRoute(
        path: '/cadastro',
        builder: (context, state) => const CadastroScreen(),
      ),
      GoRoute(path: '/home', builder: (context, state) => const HomeScreen()),
      GoRoute(
        path: '/disciplinas',
        builder: (context, state) => const DisciplinasScreen(),
      ),
      GoRoute(
        path: '/community',
        builder: (context, state) => const CommunityScreen(),
      ),
      GoRoute(
        path: '/community/blocked',
        builder: (context, state) => const CommunityBlockedScreen(),
      ),
      GoRoute(
        path: '/community/students/:id',
        builder: (context, state) => CommunityProfileScreen(
          studentId: int.parse(state.pathParameters['id']!),
        ),
      ),
      GoRoute(
        path: '/community/students/:id/followers',
        builder: (context, state) => CommunityRelationsScreen(
          studentId: int.parse(state.pathParameters['id']!),
          relation: 'followers',
        ),
      ),
      GoRoute(
        path: '/community/students/:id/following',
        builder: (context, state) => CommunityRelationsScreen(
          studentId: int.parse(state.pathParameters['id']!),
          relation: 'following',
        ),
      ),
      GoRoute(
        path: '/community/students/:id/achievements',
        builder: (context, state) {
          final student = state.extra;
          if (student is CommunityStudent) {
            return CommunityAchievementsScreen(student: student);
          }
          return const PlaceholderScreen(
            title: 'Conquistas',
            message: 'As conquistas não estão disponíveis nesta navegação.',
          );
        },
      ),
      GoRoute(
        path: '/trilhas',
        builder: (context, state) => const TrilhasScreen(),
      ),
      GoRoute(path: '/quiz', builder: (context, state) => const QuizScreen()),
      GoRoute(
        path: '/resultado',
        builder: (context, state) => const ResultadoScreen(),
      ),
      GoRoute(
        path: '/ranking',
        builder: (context, state) => const RankingScreen(),
      ),
      GoRoute(
        path: '/perfil',
        builder: (context, state) => const PerfilScreen(),
      ),
      GoRoute(
        path: '/desempenho',
        builder: (context, state) => const DesempenhoScreen(),
      ),
      GoRoute(path: '/metas', builder: (context, state) => const MetasScreen()),
      GoRoute(
        path: '/conquistas',
        builder: (context, state) => const ConquistasScreen(),
      ),
    ],
  );
}
