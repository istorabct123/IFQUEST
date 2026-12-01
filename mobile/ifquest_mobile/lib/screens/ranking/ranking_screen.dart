import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../widgets/app_bottom_navigation.dart';
import '../common/placeholder_screen.dart';
import '../../models/ranking.dart';
import '../../services/api_service.dart';
import '../../services/ranking_service.dart';

class RankingScreen extends StatefulWidget {
  const RankingScreen({super.key});

  @override
  State<RankingScreen> createState() => _RankingScreenState();
}

class _RankingScreenState extends State<RankingScreen> {
  Future<List<RankingItem>>? _ranking;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_ranking == null) {
      final service =
          RankingService(context.read<ApiService>());
      _ranking = service.listar();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Ranking')),
      body: SafeArea(
        child: FutureBuilder<List<RankingItem>>(
          future: _ranking,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError) {
              return PlaceholderScreen(
                title: 'Ranking',
                message: context
                    .read<ApiService>()
                    .parseError(snapshot.error!)
                    .message,
              );
            }
            final items = snapshot.data ?? [];
            if (items.isEmpty) {
              return const PlaceholderScreen(
                title: 'Ranking',
                message: 'Ainda não há participantes no ranking.',
              );
            }
            return ListView(
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(18),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.emoji_events_rounded,
                          color: AppColors.accentDark,
                          size: 32,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Text(
                            '${items.length} participantes no ranking',
                            style: const TextStyle(
                              color: AppColors.forest,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                ...items.asMap().entries.map(
                      (entry) => Card(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 14,
                            vertical: 8,
                          ),
                          child: ListTile(
                            contentPadding: EdgeInsets.zero,
                            leading: CircleAvatar(
                              backgroundColor: switch (entry.key) {
                                0 => AppColors.accent.withValues(alpha: 0.2),
                                1 => const Color(0xFFE9EDF0),
                                2 => const Color(0xFFF2E2D6),
                                _ => AppColors.primary.withValues(alpha: 0.1),
                              },
                              foregroundColor: switch (entry.key) {
                                0 => AppColors.accentDark,
                                1 => const Color(0xFF59656D),
                                2 => const Color(0xFF8A5A3C),
                                _ => AppColors.primary,
                              },
                              child: Text(
                                '${entry.key + 1}',
                                style: const TextStyle(
                                  fontWeight: FontWeight.w800,
                                ),
                              ),
                            ),
                            title: Text(
                              entry.value.nome,
                              style: const TextStyle(
                                color: AppColors.forest,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            trailing: Text(
                              '${entry.value.pontuacao} XP',
                              style: const TextStyle(
                                color: AppColors.primary,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
              ],
            );
          },
        ),
      ),
      bottomNavigationBar: const AppBottomNavigation(
        currentLocation: '/ranking',
      ),
    );
  }
}
