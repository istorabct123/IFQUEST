import 'dart:async';
import 'dart:developer' as developer;

import 'package:dio/dio.dart';
import 'package:flutter/services.dart';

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
          if (_isAuthRequest(options.path)) {
            _logAuthRequest(
              'request',
              method: options.method,
              uri: options.uri,
            );
          }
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
        onResponse: (response, handler) {
          if (_isAuthRequest(response.requestOptions.path)) {
            _logAuthRequest(
              'response',
              method: response.requestOptions.method,
              uri: response.requestOptions.uri,
              statusCode: response.statusCode,
            );
          }
          handler.next(response);
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          if (_isAuthRequest(request.path)) {
            logAuthFailure(
              'http_request',
              error,
              method: request.method,
              uri: request.uri,
            );
          }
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
          } on DioException catch (refreshError) {
            logAuthFailure('token_refresh', refreshError);
            await this.authService.clearSession();
            handler.next(error);
          } catch (refreshError) {
            logAuthFailure('token_refresh', refreshError);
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
    final normalizedPath = _normalizedPath(path);
    return normalizedPath.endsWith('/auth/login/') ||
        normalizedPath.endsWith('/auth/register/') ||
        normalizedPath.endsWith('/auth/refresh/') ||
        normalizedPath.endsWith('/auth/logout/');
  }

  bool _isAuthRequest(String path) =>
      _normalizedPath(path).split('/').contains('auth');

  String _normalizedPath(String path) {
    final uriPath = Uri.parse(path).path;
    return uriPath.startsWith('/') ? uriPath : '/$uriPath';
  }

  void _logAuthRequest(
    String event, {
    required String method,
    required Uri uri,
    int? statusCode,
  }) {
    final safeUri = Uri(
      scheme: uri.scheme,
      host: uri.host,
      port: uri.hasPort ? uri.port : null,
      path: uri.path,
    );
    final status = statusCode == null ? '' : ' status=$statusCode';
    developer.log(
      '$event method=$method url=$safeUri$status',
      name: 'ifquest.auth',
    );
  }

  void logAuthFailure(String stage, Object error, {String? method, Uri? uri}) {
    final location = uri == null
        ? ''
        : ' method=${method ?? ''} url=${Uri(scheme: uri.scheme, host: uri.host, port: uri.hasPort ? uri.port : null, path: uri.path)}';
    final details = switch (error) {
      DioException() =>
        ' status=${error.response?.statusCode ?? 'none'}'
            ' dio_type=${error.type.name}'
            ' message=${_safeLogMessage(error.message ?? '')}',
      FormatException() => ' message=${_safeLogMessage(error.message)}',
      TypeError() => ' message=${_safeLogMessage(error.toString())}',
      PlatformException() =>
        ' message=${_safeLogMessage('${error.code}: ${error.message ?? ''}')}',
      MissingPluginException() =>
        ' message=${_safeLogMessage(error.message ?? '')}',
      ApiException() => ' message=${_safeLogMessage(error.message)}',
      _ => '',
    };
    developer.log(
      'stage=$stage error_type=${error.runtimeType}$location$details',
      name: 'ifquest.auth',
      level: 1000,
    );
  }

  String _safeLogMessage(String message) {
    return message
        .replaceAll(RegExp(r'https?://[^\s]+'), '[url]')
        .replaceAll(
          RegExp(r'Bearer\s+\S+', caseSensitive: false),
          'Bearer [redacted]',
        )
        .replaceAll(RegExp(r'eyJ[\w-]*\.[\w-]*\.[\w-]*'), '[redacted-token]');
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
