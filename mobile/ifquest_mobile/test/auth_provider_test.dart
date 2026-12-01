import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ifquest_mobile/providers/auth_provider.dart';
import 'package:ifquest_mobile/services/api_service.dart';
import 'package:ifquest_mobile/services/auth_service.dart';

void main() {
  test('login 401 does not enter the protected-token refresh flow', () async {
    final authService = _TrackingAuthService();
    final dio = Dio(BaseOptions(baseUrl: 'https://test.local/api/v1/'))
      ..httpClientAdapter = _UnauthorizedAdapter();
    final apiService = ApiService(dio: dio, authService: authService);
    addTearDown(() => dio.close(force: true));

    await expectLater(
      apiService.post(
        'auth/login/',
        data: {'username': 'student', 'password': 'not-logged'},
      ),
      throwsA(isA<DioException>()),
    );

    expect(authService.refreshTokenReads, 0);
  });

  test('login reports profile failure instead of returning success', () async {
    final provider = AuthProvider(
      apiService: _LoginTestApiService(profileFails: true),
      authService: _MemoryAuthService(),
    );
    addTearDown(provider.dispose);

    final success = await provider.login(
      username: 'student',
      password: 'not-logged',
    );

    expect(success, isFalse);
    expect(provider.isAuthenticated, isFalse);
    expect(provider.error, 'Perfil indisponível.');
  });

  test('login succeeds when both login and profile requests succeed', () async {
    final provider = AuthProvider(
      apiService: _LoginTestApiService(profileFails: false),
      authService: _MemoryAuthService(),
    );
    addTearDown(provider.dispose);

    final success = await provider.login(
      username: 'student',
      password: 'not-logged',
    );

    expect(success, isTrue);
    expect(provider.isAuthenticated, isTrue);
    expect(provider.profile?.username, 'student');
  });
}

class _MemoryAuthService extends AuthService {
  @override
  Future<void> saveTokens({
    required String access,
    required String refresh,
  }) async {}
}

class _TrackingAuthService extends _MemoryAuthService {
  int refreshTokenReads = 0;

  @override
  Future<String?> readRefreshToken() async {
    refreshTokenReads++;
    return null;
  }

  @override
  Future<void> clearSession() async {}
}

class _UnauthorizedAdapter implements HttpClientAdapter {
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    return ResponseBody.fromString('{"detail":"Invalid credentials."}', 401);
  }

  @override
  void close({bool force = false}) {}
}

class _LoginTestApiService extends ApiService {
  _LoginTestApiService({required this.profileFails})
    : super(authService: _MemoryAuthService());

  final bool profileFails;

  @override
  Future<Response<T>> post<T>(String path, {dynamic data}) async {
    return Response<T>(
      requestOptions: RequestOptions(path: path),
      data: {
        'access': 'test-access-token',
        'refresh': 'test-refresh-token',
        'user': _profile,
      } as T,
    );
  }

  @override
  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
  }) async {
    final requestOptions = RequestOptions(path: path);
    if (profileFails) {
      throw DioException(
        requestOptions: requestOptions,
        response: Response<dynamic>(
          requestOptions: requestOptions,
          statusCode: 503,
          data: {'detail': 'Perfil indisponível.'},
        ),
      );
    }
    return Response<T>(requestOptions: requestOptions, data: _profile as T);
  }

  Map<String, dynamic> get _profile => {
    'id': 1,
    'username': 'student',
    'matricula': '123',
    'curso': 'Computação',
    'pontuacao_total': 0,
    'vidas': 5,
    'dias_seguidos': 0,
  };
}
