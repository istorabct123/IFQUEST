import 'api_service.dart';

class StudentService {
  StudentService(this.api);

  final ApiService api;

  Future<Map<String, dynamic>> desempenho() async {
    final response = await api.get('desempenho/');
    return Map<String, dynamic>.from(response.data as Map);
  }

  Future<List<Map<String, dynamic>>> metas() async {
    final response = await api.get('metas/');
    final data = response.data;
    final results = data is Map
        ? (data['results'] as List<dynamic>? ?? [])
        : (data as List<dynamic>);
    return results
        .whereType<Map>()
        .map((item) => Map<String, dynamic>.from(item))
        .toList();
  }

  Future<Map<String, dynamic>> criarMeta({
    required int disciplinaId,
    required double notaAlvo,
  }) async {
    final response = await api.post(
      'metas/',
      data: {
        'disciplina_id': disciplinaId,
        'nota_alvo': notaAlvo,
      },
    );
    return Map<String, dynamic>.from(response.data as Map);
  }

  Future<List<Map<String, dynamic>>> conquistas() async {
    final response = await api.get('conquistas/');
    final data = response.data as List<dynamic>;
    return data
        .whereType<Map>()
        .map((item) => Map<String, dynamic>.from(item))
        .toList();
  }
}
