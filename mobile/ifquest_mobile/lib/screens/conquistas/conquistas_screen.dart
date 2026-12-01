import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../services/api_service.dart';
import '../../services/student_service.dart';
import '../common/placeholder_screen.dart';

class ConquistasScreen extends StatefulWidget {
  const ConquistasScreen({super.key});

  @override
  State<ConquistasScreen> createState() => _ConquistasScreenState();
}

class _ConquistasScreenState extends State<ConquistasScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future = StudentService(context.read<ApiService>())
        .conquistas();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Conquistas')),
      body: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PlaceholderScreen(
              title: 'Conquistas',
              message: context
                  .read<ApiService>()
                  .parseError(snapshot.error!)
                  .message,
            );
          }
          final conquistas = snapshot.data ?? [];
          if (conquistas.isEmpty) {
            return const PlaceholderScreen(
              title: 'Conquistas',
              message: 'Nenhuma conquista disponível.',
            );
          }
          return ListView(
            padding: const EdgeInsets.all(20),
            children: conquistas.map((conquista) {
              return Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    children: [
                      ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: Container(
                          width: 48,
                          height: 48,
                          alignment: Alignment.center,
                          decoration: BoxDecoration(
                            color: AppColors.accent.withValues(alpha: 0.16),
                            borderRadius: BorderRadius.circular(15),
                          ),
                          child: Text(
                            conquista['icone'] as String? ?? '🏅',
                            style: const TextStyle(fontSize: 23),
                          ),
                        ),
                        title: Text(
                          conquista['nome'] as String? ?? '',
                          style: const TextStyle(
                            color: AppColors.forest,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        subtitle: Text(
                          conquista['descricao'] as String? ?? '',
                        ),
                        trailing: Icon(
                          conquista['desbloqueada'] == true
                              ? Icons.check_circle_rounded
                              : Icons.lock_outline,
                          color: conquista['desbloqueada'] == true
                              ? AppColors.primary
                              : AppColors.textMuted,
                        ),
                      ),
                      if (conquista['desbloqueada'] != true) ...[
                        const SizedBox(height: 8),
                        LinearProgressIndicator(
                          value: ((conquista['progresso_atual'] as num? ?? 0) /
                                  (conquista['quantidade_necessaria'] as num? ??
                                      1))
                              .clamp(0, 1)
                              .toDouble(),
                          minHeight: 6,
                          borderRadius: BorderRadius.circular(8),
                          color: AppColors.primary,
                          backgroundColor:
                              AppColors.primary.withValues(alpha: 0.12),
                        ),
                        const SizedBox(height: 5),
                        Align(
                          alignment: Alignment.centerRight,
                          child: Text(
                            '${conquista['progresso_atual'] ?? 0} / '
                            '${conquista['quantidade_necessaria'] ?? 1}',
                            style: const TextStyle(
                              color: AppColors.textMuted,
                              fontSize: 11,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              );
            }).toList(),
          );
        },
      ),
    );
  }
}
