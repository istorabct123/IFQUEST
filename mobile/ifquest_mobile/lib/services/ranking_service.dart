import '../models/ranking.dart';
import 'api_service.dart';

class RankingService {
  RankingService(this.api);

  final ApiService api;

  Future<List<RankingItem>> listar() async {
    final response = await api.get('ranking/');
    final data = response.data;
    final results = data is Map
        ? (data['results'] as List<dynamic>? ?? [])
        : (data as List<dynamic>);
    return results
        .whereType<Map>()
        .map(
          (item) => RankingItem.fromJson(
            Map<String, dynamic>.from(item),
          ),
        )
        .toList();
  }

  Future<Map<String, dynamic>> minhaPosicao() async {
    final response = await api.get('ranking/minha-posicao/');
    return Map<String, dynamic>.from(response.data as Map);
  }
}
