import 'package:flutter_test/flutter_test.dart';
import 'package:dio/dio.dart';
import 'package:go_router/go_router.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'package:ifquest_mobile/main.dart';
import 'package:ifquest_mobile/models/community.dart';
import 'package:ifquest_mobile/models/disciplina.dart';
import 'package:ifquest_mobile/providers/auth_provider.dart';
import 'package:ifquest_mobile/screens/community/community_profile_screen.dart';
import 'package:ifquest_mobile/screens/community/community_screen.dart';
import 'package:ifquest_mobile/screens/quiz/quiz_screen.dart';
import 'package:ifquest_mobile/services/api_service.dart';
import 'package:ifquest_mobile/screens/login/login_screen.dart';
import 'package:ifquest_mobile/widgets/app_brand.dart';

Widget testApp() {
  return MultiProvider(
    providers: [
      Provider<ApiService>(create: (_) => ApiService()),
      ChangeNotifierProxyProvider<ApiService, AuthProvider>(
        create: (context) =>
            AuthProvider(apiService: context.read<ApiService>()),
        update: (_, api, previous) => previous ?? AuthProvider(apiService: api),
      ),
    ],
    child: const IFQuestApp(),
  );
}

void main() {
  testWidgets('Splash displays the IFQUEST brand', (tester) async {
    await tester.pumpWidget(testApp());
    await tester.pump();

    expect(find.byType(AppBrand), findsOneWidget);
  });

  testWidgets('Login screen renders required fields', (tester) async {
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiService>(create: (_) => ApiService()),
          ChangeNotifierProxyProvider<ApiService, AuthProvider>(
            create: (context) =>
                AuthProvider(apiService: context.read<ApiService>()),
            update: (_, api, previous) =>
                previous ?? AuthProvider(apiService: api),
          ),
        ],
        child: const MaterialApp(home: LoginScreen()),
      ),
    );
    await tester.pump();

    expect(find.text('Entrar'), findsWidgets);
  });

  testWidgets('Quiz back button returns without submitting the session', (
    tester,
  ) async {
    final api = _QuizTestApiService();
    final router = GoRouter(
      initialLocation: '/disciplinas',
      routes: [
        GoRoute(
          path: '/disciplinas',
          builder: (context, state) => Scaffold(
            body: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Text('Menu de disciplinas'),
                  TextButton(
                    onPressed: () => context.push<void>(
                      '/quiz',
                      extra: Disciplina(
                        id: 1,
                        nome: 'Matemática',
                        descricao: '',
                        totalQuestoes: 1,
                      ),
                    ),
                    child: const Text('Abrir quiz'),
                  ),
                ],
              ),
            ),
          ),
        ),
        GoRoute(path: '/quiz', builder: (context, state) => const QuizScreen()),
        GoRoute(
          path: '/resultado',
          builder: (context, state) => const Scaffold(body: Text('Resultado')),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      Provider<ApiService>.value(
        value: api,
        child: MaterialApp.router(routerConfig: router),
      ),
    );
    await tester.tap(find.text('Abrir quiz'));
    await tester.pumpAndSettle();

    expect(find.text('Questão de teste'), findsOneWidget);
    expect(find.text('Voltar'), findsOneWidget);
    await tester.tap(find.text('Voltar'));
    await tester.pumpAndSettle();

    expect(find.text('Menu de disciplinas'), findsOneWidget);
    expect(api.answerCalls, 0);
  });

  testWidgets('Community opens a public profile and its achievements', (
    tester,
  ) async {
    final api = _CommunityTestApiService();
    final router = GoRouter(
      initialLocation: '/community',
      routes: [
        GoRoute(
          path: '/community',
          builder: (context, state) => const CommunityScreen(),
        ),
        GoRoute(
          path: '/community/students/:id',
          builder: (context, state) => CommunityProfileScreen(
            studentId: int.parse(state.pathParameters['id']!),
          ),
        ),
        GoRoute(
          path: '/community/students/:id/achievements',
          builder: (context, state) => CommunityAchievementsScreen(
            student: state.extra! as CommunityStudent,
          ),
        ),
      ],
    );
    addTearDown(router.dispose);

    await tester.pumpWidget(
      Provider<ApiService>.value(
        value: api,
        child: MaterialApp.router(routerConfig: router),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Comunidade'), findsWidgets);
    expect(find.text('Estudante teste'), findsOneWidget);
    await tester.tap(find.text('Estudante teste').first);
    await tester.pumpAndSettle();

    expect(find.text('@estudante_teste'), findsOneWidget);
    await tester.ensureVisible(find.text('Ver todas'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ver todas'));
    await tester.pumpAndSettle();

    expect(find.text('Conquistas públicas'), findsOneWidget);
    expect(find.text('Primeiro passo'), findsOneWidget);
  });
}

class _QuizTestApiService extends ApiService {
  int answerCalls = 0;

  @override
  Future<Response<T>> post<T>(String path, {dynamic data}) async {
    if (path.contains('/responder/')) answerCalls++;
    return Response<T>(
      requestOptions: RequestOptions(path: path),
      data: <String, dynamic>{
        'id': 42,
        'disciplina': {'id': 1, 'nome': 'Matemática'},
        'finalizada': false,
        'total_questoes': 1,
        'respondidas': 0,
        'questao': {
          'id': 9,
          'enunciado': 'Questão de teste',
          'alternativas': [
            {'letra': 'a', 'texto': 'Alternativa A'},
            {'letra': 'b', 'texto': 'Alternativa B'},
          ],
        },
      } as T,
    );
  }
}

class _CommunityTestApiService extends ApiService {
  @override
  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
  }) async {
    final data = path == 'community/students/'
        ? {
            'count': 1,
            'next': null,
            'results': [_studentData],
          }
        : _studentData;
    return Response<T>(
      requestOptions: RequestOptions(path: path),
      data: data as T,
    );
  }

  Map<String, dynamic> get _studentData => {
    'id': 7,
    'nome': 'Estudante teste',
    'usuario': 'estudante_teste',
    'perfil_publico': true,
    'is_self': false,
    'segue': false,
    'estatisticas_visiveis': true,
    'estatisticas': {
      'pontuacao': 750,
      'nivel': 2,
      'questoes_respondidas': 12,
      'aproveitamento': 75.0,
      'dias_seguidos': 3,
      'sessoes_concluidas': 2,
      'seguidores': 1,
      'seguindo': 0,
    },
    'conquistas_visiveis': true,
    'conquistas': [
      {
        'codigo': 'primeiro_passo',
        'nome': 'Primeiro passo',
        'descricao': 'Respondeu à primeira questão.',
        'icone': '🌱',
        'categoria': 'estudo',
      },
    ],
  };
}
