import '../models/community.dart';
import 'api_service.dart';

class CommunityService {
  CommunityService(this.api);

  final ApiService api;

  Future<CommunityPage> students({String search = '', int page = 1}) async {
    final response = await api.get(
      'community/students/',
      queryParameters: {'search': search, 'page': page},
    );
    return CommunityPage.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<CommunityStudent> profile(int id) async {
    final response = await api.get('community/students/$id/');
    return CommunityStudent.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<CommunityPage> relations(
    int id, {
    required String relation,
    int page = 1,
  }) async {
    final response = await api.get(
      'community/students/$id/$relation/',
      queryParameters: {'page': page},
    );
    return CommunityPage.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<CommunityPage> blocked({int page = 1}) async {
    final response = await api.get(
      'community/blocked/',
      queryParameters: {'page': page},
    );
    return CommunityPage.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<void> follow(int id) async {
    await api.post('community/students/$id/follow/');
  }

  Future<void> unfollow(int id) async {
    await api.delete('community/students/$id/follow/');
  }

  Future<void> block(int id) async {
    await api.post('community/students/$id/block/');
  }

  Future<void> unblock(int id) async {
    await api.delete('community/students/$id/block/');
  }

  Future<void> report(
    int id, {
    required String reason,
    required String details,
  }) async {
    await api.post(
      'community/students/$id/report/',
      data: {'motivo': reason, 'detalhes': details},
    );
  }

  Future<Map<String, dynamic>> privacy() async {
    final response = await api.get('community/privacy/');
    return Map<String, dynamic>.from(response.data as Map);
  }

  Future<Map<String, dynamic>> updatePrivacy(
    Map<String, dynamic> preferences,
  ) async {
    final response = await api.patch('community/privacy/', data: preferences);
    return Map<String, dynamic>.from(response.data as Map);
  }
}
