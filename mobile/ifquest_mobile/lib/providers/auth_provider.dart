import 'package:flutter/foundation.dart';

import '../models/aluno.dart';
import '../services/api_service.dart';
import '../services/auth_service.dart';

class AuthProvider extends ChangeNotifier {
  AuthProvider({
    ApiService? apiService,
    AuthService? authService,
  })  : _apiService = apiService ?? ApiService(),
        _authService = authService ?? AuthService();

  final ApiService _apiService;
  final AuthService _authService;

  bool _isAuthenticated = false;
  bool _isCheckingSession = true;
  bool _isLoading = false;
  String? _error;
  AlunoProfile? _profile;

  bool get isAuthenticated => _isAuthenticated;
  bool get isCheckingSession => _isCheckingSession;
  bool get isLoading => _isLoading;
  String? get error => _error;
  AlunoProfile? get profile => _profile;

  Future<void> restoreSession() async {
    _isCheckingSession = true;
    notifyListeners();
    final access = await _authService.readAccessToken();
    final refresh = await _authService.readRefreshToken();
    if (access == null || access.isEmpty ||
        refresh == null || refresh.isEmpty) {
      await _authService.clearSession();
      _isAuthenticated = false;
      _isCheckingSession = false;
      notifyListeners();
      return;
    }
    await loadProfile();
  }

  Future<bool> login({
    required String username,
    required String password,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final response = await _apiService.post(
        'auth/login/',
        data: {'username': username, 'password': password},
      );
      await _authService.saveTokens(
        access: response.data['access'] as String,
        refresh: response.data['refresh'] as String,
      );
      _profile = AlunoProfile.fromJson(
        response.data['user'] as Map<String, dynamic>,
      );
      _isAuthenticated = true;
      _isLoading = false;
      notifyListeners();
      await loadProfile();
      return true;
    } catch (error) {
      _error = _apiService.parseError(error).message;
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<bool> register({
    required String username,
    required String password,
    required String confirmPassword,
    required String matricula,
    required String curso,
  }) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final response = await _apiService.post(
        'auth/register/',
        data: {
          'usuario': username,
          'senha': password,
          'confirmar_senha': confirmPassword,
          'matricula': matricula,
          'curso': curso,
        },
      );
      await _authService.saveTokens(
        access: response.data['access'] as String,
        refresh: response.data['refresh'] as String,
      );
      _profile = AlunoProfile.fromJson(
        response.data['user'] as Map<String, dynamic>,
      );
      _isAuthenticated = true;
      _isLoading = false;
      notifyListeners();
      return true;
    } catch (error) {
      _error = _apiService.parseError(error).message;
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<void> loadProfile() async {
    try {
      final response = await _apiService.get('auth/profile/');
      _profile = AlunoProfile.fromJson(
        response.data as Map<String, dynamic>,
      );
      _isAuthenticated = true;
      _error = null;
    } catch (error) {
      _isAuthenticated = false;
      _error = _apiService.parseError(error).message;
    } finally {
      _isCheckingSession = false;
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> updateProfile({required String curso}) async {
    _isLoading = true;
    _error = null;
    notifyListeners();
    try {
      final response = await _apiService.patch(
        'auth/profile/',
        data: {'curso': curso},
      );
      _profile = AlunoProfile.fromJson(
        response.data as Map<String, dynamic>,
      );
      _isLoading = false;
      notifyListeners();
      return true;
    } catch (error) {
      _error = _apiService.parseError(error).message;
      _isLoading = false;
      notifyListeners();
      return false;
    }
  }

  Future<void> logout() async {
    final refresh = await _authService.readRefreshToken();
    try {
      if (refresh != null && refresh.isNotEmpty) {
        await _apiService.post(
          'auth/logout/',
          data: {'refresh': refresh},
        );
      }
    } catch (_) {
      // Local cleanup still ends the Flutter session.
    } finally {
      await _authService.clearSession();
      _profile = null;
      _isAuthenticated = false;
      _error = null;
      notifyListeners();
    }
  }
}
