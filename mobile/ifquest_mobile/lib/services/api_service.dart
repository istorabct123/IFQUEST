import 'dart:async';

import 'package:dio/dio.dart';

import '../core/config/api_config.dart';
import 'auth_service.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

class ApiService {
  ApiService({Dio? dio, AuthService? authService})
    : authService = authService ?? AuthService(),
      dio =
          dio ??
          Dio(
            BaseOptions(
              baseUrl: ApiConfig.baseUrl,
              connectTimeout: const Duration(seconds: 15),
              receiveTimeout: const Duration(seconds: 15),
              headers: const {'Accept': 'application/json'},
            ),
          ) {
    this.dio.interceptors.clear();
    this.dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          if (_isAuthPublic(options.path)) {
            handler.next(options);
            return;
          }
          final access = await this.authService.readAccessToken();
          if (access != null && access.isNotEmpty) {
            options.headers['Authorization'] = 'Bearer $access';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          if (error.response?.statusCode != 401 ||
              _isAuthPublic(request.path) ||
              request.extra['refresh_attempt'] == true) {
            handler.next(error);
            return;
          }

          final refresh = await this.authService.readRefreshToken();
          if (refresh == null || refresh.isEmpty) {
            await this.authService.clearSession();
            handler.next(error);
            return;
          }

          try {
            final renewed = await _refreshLock.refresh(() => _refresh(refresh));
            await this.authService.saveAccessToken(renewed);
            request.extra['refresh_attempt'] = true;
            request.headers['Authorization'] = 'Bearer $renewed';
            final response = await this.dio.fetch<dynamic>(request);
            handler.resolve(response);
          } on DioException {
            await this.authService.clearSession();
            handler.next(error);
          } catch (_) {
            await this.authService.clearSession();
            handler.next(error);
          }
        },
      ),
    );
  }

  final Dio dio;
  final AuthService authService;
  final _RefreshLock _refreshLock = _RefreshLock();

  bool _isAuthPublic(String path) {
    return path.contains('/auth/login/') ||
        path.contains('/auth/register/') ||
        path.contains('/auth/refresh/') ||
        path.contains('/auth/logout/');
  }

  Future<String> _refresh(String refresh) async {
    final dio = Dio(
      BaseOptions(
        baseUrl: ApiConfig.baseUrl,
        connectTimeout: const Duration(seconds: 15),
        receiveTimeout: const Duration(seconds: 15),
      ),
    );
    final response = await dio.post(
      'auth/refresh/',
      data: {'refresh': refresh},
    );
    final access = response.data['access'] as String?;
    if (access == null) {
      throw ApiException('Resposta de renovação inválida.');
    }
    final newRefresh = response.data['refresh'] as String?;
    if (newRefresh != null) {
      await authService.storage.write(
        key: 'ifquest_refresh_token',
        value: newRefresh,
      );
    }
    return access;
  }

  Future<Response<T>> get<T>(
    String path, {
    Map<String, dynamic>? queryParameters,
  }) => dio.get<T>(path, queryParameters: queryParameters);

  Future<Response<T>> post<T>(String path, {dynamic data}) =>
      dio.post<T>(path, data: data);

  Future<Response<T>> patch<T>(String path, {dynamic data}) =>
      dio.patch<T>(path, data: data);

  Future<Response<T>> delete<T>(String path, {dynamic data}) =>
      dio.delete<T>(path, data: data);

  ApiException parseError(Object error) {
    if (error is DioException) {
      final status = error.response?.statusCode;
      final data = error.response?.data;
      if (error.type == DioExceptionType.connectionTimeout ||
          error.type == DioExceptionType.receiveTimeout ||
          error.type == DioExceptionType.sendTimeout) {
        return ApiException(
          'Tempo limite excedido. Verifique sua conexão.',
          statusCode: status,
        );
      }
      if (error.type == DioExceptionType.connectionError) {
        return ApiException(
          'Não foi possível conectar ao IFQUEST.',
          statusCode: status,
        );
      }
      if (data is Map) {
        final detail = data['detail'];
        if (detail is String) {
          return ApiException(detail, statusCode: status);
        }
        final messages = <String>[];
        data.forEach((key, value) {
          if (value is List) {
            messages.addAll(value.map((item) => '$key: $item'));
          } else if (value is String) {
            messages.add('$key: $value');
          }
        });
        if (messages.isNotEmpty) {
          return ApiException(messages.join('\n'), statusCode: status);
        }
      }
      return ApiException(
        'Não foi possível concluir a operação.',
        statusCode: status,
      );
    }
    if (error is ApiException) return error;
    return ApiException('Erro inesperado.');
  }
}

class _RefreshLock {
  Future<String>? _operation;

  Future<String> refresh(Future<String> Function() action) {
    return _operation ??= action().whenComplete(() {
      _operation = null;
    });
  }
}
