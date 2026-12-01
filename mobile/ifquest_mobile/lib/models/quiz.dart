class QuizQuestion {
  QuizQuestion({
    required this.id,
    required this.enunciado,
    required this.alternativas,
  });

  final int id;
  final String enunciado;
  final List<QuizAlternative> alternativas;

  factory QuizQuestion.fromJson(Map<String, dynamic> json) {
    return QuizQuestion(
      id: json['id'] as int? ?? 0,
      enunciado: json['enunciado'] as String? ?? '',
      alternativas: (json['alternativas'] as List<dynamic>? ?? [])
          .whereType<Map>()
          .map(
            (item) => QuizAlternative.fromJson(
              Map<String, dynamic>.from(item),
            ),
          )
          .toList(),
    );
  }
}

class QuizAlternative {
  QuizAlternative({required this.letra, required this.texto});

  final String letra;
  final String texto;

  factory QuizAlternative.fromJson(Map<String, dynamic> json) {
    return QuizAlternative(
      letra: json['letra'] as String? ?? '',
      texto: json['texto'] as String? ?? '',
    );
  }
}

class QuizStart {
  QuizStart({
    required this.id,
    required this.disciplinaId,
    required this.disciplinaNome,
    required this.totalQuestoes,
    required this.respondidas,
    required this.finalizada,
    required this.questao,
  });

  final int id;
  final int disciplinaId;
  final String disciplinaNome;
  final int totalQuestoes;
  final int respondidas;
  final bool finalizada;
  final QuizQuestion? questao;

  factory QuizStart.fromJson(Map<String, dynamic> json) {
    final disciplina = json['disciplina'] as Map?;
    final questao = json['questao'] as Map?;
    return QuizStart(
      id: json['id'] as int? ?? 0,
      disciplinaId: disciplina?['id'] as int? ?? 0,
      disciplinaNome: disciplina?['nome'] as String? ?? '',
      totalQuestoes: json['total_questoes'] as int? ?? 0,
      respondidas: json['respondidas'] as int? ?? 0,
      finalizada: json['finalizada'] as bool? ?? false,
      questao: questao == null
          ? null
          : QuizQuestion.fromJson(
              Map<String, dynamic>.from(questao),
            ),
    );
  }
}

class QuizAnswer {
  QuizAnswer({
    required this.correta,
    required this.alternativaCorreta,
    required this.vidas,
    required this.pontuacaoSessao,
  });

  final bool correta;
  final String alternativaCorreta;
  final int vidas;
  final int pontuacaoSessao;

  factory QuizAnswer.fromJson(Map<String, dynamic> json) {
    return QuizAnswer(
      correta: json['correta'] as bool? ?? false,
      alternativaCorreta: json['alternativa_correta'] as String? ?? '',
      vidas: json['vidas'] as int? ?? 0,
      pontuacaoSessao: json['pontuacao_sessao'] as int? ?? 0,
    );
  }
}

class QuizResult {
  QuizResult({
    required this.id,
    required this.acertos,
    required this.erros,
    required this.total,
    required this.aproveitamento,
    required this.nota,
    required this.pontuacao,
  });

  final int id;
  final int acertos;
  final int erros;
  final int total;
  final double aproveitamento;
  final double? nota;
  final int pontuacao;

  factory QuizResult.fromJson(Map<String, dynamic> json) {
    return QuizResult(
      id: json['id'] as int? ?? 0,
      acertos: json['acertos'] as int? ?? 0,
      erros: json['erros'] as int? ?? 0,
      total: json['total'] as int? ?? 0,
      aproveitamento: (json['aproveitamento'] as num?)?.toDouble() ?? 0,
      nota: (json['nota'] as num?)?.toDouble(),
      pontuacao: json['pontuacao'] as int? ?? 0,
    );
  }
}
