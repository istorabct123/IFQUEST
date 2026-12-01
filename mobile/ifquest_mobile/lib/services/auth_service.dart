import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class AuthService {
  AuthService({FlutterSecureStorage? storage})
      : storage = storage ?? const FlutterSecureStorage();

  static const _accessTokenKey = 'ifquest_access_token';
  static const _refreshTokenKey = 'ifquest_refresh_token';

  final FlutterSecureStorage storage;

  Future<String?> readAccessToken() =>
      storage.read(key: _accessTokenKey);

  Future<String?> readRefreshToken() =>
      storage.read(key: _refreshTokenKey);

  Future<void> clearSession() async {
    await storage.delete(key: _accessTokenKey);
    await storage.delete(key: _refreshTokenKey);
  }

  Future<void> saveTokens({
    required String access,
    required String refresh,
  }) async {
    await storage.write(key: _accessTokenKey, value: access);
    await storage.write(key: _refreshTokenKey, value: refresh);
  }

  Future<void> saveAccessToken(String access) =>
      storage.write(key: _accessTokenKey, value: access);
}
