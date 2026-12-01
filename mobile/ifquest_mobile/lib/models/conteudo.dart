class ConteudoTrilha {
  ConteudoTrilha({
    required this.id,
    required this.titulo,
    required this.descricao,
    required this.ordem,
    required this.materialTeorico,
    required this.exemplosPraticos,
    required this.prerequisito,
    required this.progresso,
  });

  final int id;
  final String titulo;
  final String descricao;
  final int ordem;
  final String materialTeorico;
  final String exemplosPraticos;
  final int? prerequisito;
  final Map<String, dynamic>? progresso;

  factory ConteudoTrilha.fromJson(Map<String, dynamic> json) {
    return ConteudoTrilha(
      id: json['id'] as int? ?? 0,
      titulo: json['titulo'] as String? ?? '',
      descricao: json['descricao'] as String? ?? '',
      ordem: json['ordem'] as int? ?? 0,
      materialTeorico: json['material_teorico'] as String? ?? '',
      exemplosPraticos: json['exemplos_praticos'] as String? ?? '',
      prerequisito: json['prerequisito'] as int?,
      progresso: json['progresso'] is Map
          ? Map<String, dynamic>.from(json['progresso'] as Map)
          : null,
    );
  }
}

class Trilha {
  Trilha({
    required this.id,
    required this.nome,
    required this.descricao,
    required this.totalQuestoes,
    required this.conteudos,
  });

  final int id;
  final String nome;
  final String descricao;
  final int totalQuestoes;
  final List<ConteudoTrilha> conteudos;

  factory Trilha.fromJson(Map<String, dynamic> json) {
    return Trilha(
      id: json['id'] as int? ?? 0,
      nome: json['nome'] as String? ?? '',
      descricao: json['descricao'] as String? ?? '',
      totalQuestoes: json['total_questoes'] as int? ?? 0,
      conteudos: (json['conteudos'] as List<dynamic>? ?? [])
          .whereType<Map>()
          .map(
            (item) => ConteudoTrilha.fromJson(
              Map<String, dynamic>.from(item),
            ),
          )
          .toList(),
    );
  }
}
