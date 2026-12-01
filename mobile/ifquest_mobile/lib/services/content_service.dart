import '../models/conteudo.dart';
import '../models/disciplina.dart';
import 'api_service.dart';

class ContentService {
  ContentService(this.api);

  final ApiService api;

  Future<List<Disciplina>> disciplinas() async {
    final response = await api.get('disciplinas/');
    final data = response.data;
    final results = data is Map
        ? (data['results'] as List<dynamic>? ?? [])
        : (data as List<dynamic>);
    return results
        .whereType<Map>()
        .map((item) => Disciplina.fromJson(
              Map<String, dynamic>.from(item),
            ))
        .toList();
  }

  Future<Disciplina> disciplina(int id) async {
    final response = await api.get('disciplinas/$id/');
    return Disciplina.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<List<Trilha>> trilhas() async {
    final response = await api.get('trilhas/');
    final data = response.data;
    final results = data is Map
        ? (data['results'] as List<dynamic>? ?? [])
        : (data as List<dynamic>);
    return results
        .whereType<Map>()
        .map((item) => Trilha.fromJson(
              Map<String, dynamic>.from(item),
            ))
        .toList();
  }
}
