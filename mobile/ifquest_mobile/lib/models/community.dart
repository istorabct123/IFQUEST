class CommunityStudent {
  CommunityStudent({
    required this.id,
    required this.name,
    required this.username,
    required this.isSelf,
    required this.follows,
    required this.followers,
    required this.following,
    required this.statsVisible,
    required this.stats,
    required this.achievementsVisible,
    required this.achievements,
  });

  final int id;
  final String name;
  final String username;
  final bool isSelf;
  final bool follows;
  final int followers;
  final int following;
  final bool statsVisible;
  final Map<String, dynamic> stats;
  final bool achievementsVisible;
  final List<Map<String, dynamic>> achievements;

  int? get score => statsVisible ? stats['pontuacao'] as int? : null;
  int? get level => statsVisible ? stats['nivel'] as int? : null;
  factory CommunityStudent.fromJson(Map<String, dynamic> json) {
    final stats = json['estatisticas'];
    final achievements = json['conquistas'];
    return CommunityStudent(
      id: json['id'] as int? ?? 0,
      name: json['nome'] as String? ?? '',
      username: json['usuario'] as String? ?? '',
      isSelf: json['is_self'] as bool? ?? false,
      follows: json['segue'] as bool? ?? false,
      followers: json['seguidores'] as int? ?? 0,
      following: json['seguindo'] as int? ?? 0,
      statsVisible: json['estatisticas_visiveis'] as bool? ?? false,
      stats: stats is Map ? Map<String, dynamic>.from(stats) : const {},
      achievementsVisible: json['conquistas_visiveis'] as bool? ?? false,
      achievements: achievements is List
          ? achievements
                .whereType<Map>()
                .map((item) => Map<String, dynamic>.from(item))
                .toList()
          : const [],
    );
  }
}

class CommunityPage {
  CommunityPage({required this.students, required this.hasMore});

  final List<CommunityStudent> students;
  final bool hasMore;

  factory CommunityPage.fromJson(Map<String, dynamic> json) {
    final results = json['results'] as List<dynamic>? ?? [];
    return CommunityPage(
      students: results
          .whereType<Map>()
          .map(
            (item) =>
                CommunityStudent.fromJson(Map<String, dynamic>.from(item)),
          )
          .toList(),
      hasMore: json['next'] != null,
    );
  }
}
