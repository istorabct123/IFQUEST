import '../models/quiz.dart';
import 'api_service.dart';

class QuizService {
  QuizService(this.api);

  final ApiService api;

  Future<QuizStart> iniciar(int disciplinaId) async {
    final response = await api.post(
      'quiz/iniciar/',
      data: {'disciplina_id': disciplinaId},
    );
    return QuizStart.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<QuizStart> consultar(int sessaoId) async {
    final response = await api.get('quiz/$sessaoId/');
    return QuizStart.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<QuizAnswer> responder({
    required int sessaoId,
    required int questaoId,
    required String alternativa,
    required double tempoResposta,
  }) async {
    final response = await api.post(
      'quiz/$sessaoId/responder/',
      data: {
        'questao_id': questaoId,
        'alternativa': alternativa,
        'tempo_resposta': tempoResposta,
      },
    );
    return QuizAnswer.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }

  Future<QuizResult> resultado(int sessaoId) async {
    final response = await api.get('quiz/$sessaoId/resultado/');
    return QuizResult.fromJson(
      Map<String, dynamic>.from(response.data as Map),
    );
  }
}
