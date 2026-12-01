class RankingItem {
  RankingItem({
    required this.id,
    required this.username,
    required this.nome,
    required this.pontuacao,
    required this.tempoMedio,
  });

  final int id;
  final String username;
  final String nome;
  final int pontuacao;
  final double tempoMedio;

  factory RankingItem.fromJson(Map<String, dynamic> json) {
    return RankingItem(
      id: json['id'] as int? ?? 0,
      username: json['username'] as String? ?? '',
      nome: json['nome'] as String? ?? '',
      pontuacao: json['pontuacao_acumulada'] as int? ?? 0,
      tempoMedio: (json['tempo_medio_geral'] as num?)?.toDouble() ?? 0,
    );
  }
}
