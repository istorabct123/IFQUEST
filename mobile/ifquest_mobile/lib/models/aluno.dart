class AlunoProfile {
  AlunoProfile({
    required this.id,
    required this.username,
    required this.matricula,
    required this.curso,
    required this.pontuacaoTotal,
    required this.vidas,
    required this.diasSeguidos,
  });

  final int id;
  final String username;
  final String matricula;
  final String curso;
  final int pontuacaoTotal;
  final int vidas;
  final int diasSeguidos;

  factory AlunoProfile.fromJson(Map<String, dynamic> json) {
    return AlunoProfile(
      id: json['id'] as int? ?? 0,
      username: json['username'] as String? ?? '',
      matricula: json['matricula'] as String? ?? '',
      curso: json['curso'] as String? ?? '',
      pontuacaoTotal: json['pontuacao_total'] as int? ?? 0,
      vidas: json['vidas'] as int? ?? 0,
      diasSeguidos: json['dias_seguidos'] as int? ?? 0,
    );
  }
}
