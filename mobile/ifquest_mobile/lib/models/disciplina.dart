class Disciplina {
  Disciplina({
    required this.id,
    required this.nome,
    required this.descricao,
    required this.totalQuestoes,
  });

  final int id;
  final String nome;
  final String descricao;
  final int totalQuestoes;

  factory Disciplina.fromJson(Map<String, dynamic> json) {
    return Disciplina(
      id: json['id'] as int? ?? 0,
      nome: json['nome'] as String? ?? '',
      descricao: json['descricao'] as String? ?? '',
      totalQuestoes: json['total_questoes'] as int? ?? 0,
    );
  }
}
