import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../services/api_service.dart';
import '../../services/student_service.dart';
import '../common/placeholder_screen.dart';

class DesempenhoScreen extends StatefulWidget {
  const DesempenhoScreen({super.key});

  @override
  State<DesempenhoScreen> createState() => _DesempenhoScreenState();
}

class _DesempenhoScreenState extends State<DesempenhoScreen> {
  late final Future<Map<String, dynamic>> _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future = StudentService(context.read<ApiService>()).desempenho();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Desempenho')),
      body: FutureBuilder<Map<String, dynamic>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PlaceholderScreen(
              title: 'Desempenho',
              message: context
                  .read<ApiService>()
                  .parseError(snapshot.error!)
                  .message,
            );
          }
          final data = snapshot.data!;
          final disciplinas =
              (data['por_disciplina'] as List<dynamic>? ?? []);
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(18),
                  child: Column(
                    children: [
                      const Icon(
                        Icons.query_stats_rounded,
                        color: AppColors.primary,
                        size: 30,
                      ),
                      const SizedBox(height: 8),
                      Text(
                        '${data['aproveitamento'] ?? 0}%',
                        style: Theme.of(context).textTheme.headlineLarge,
                      ),
                      const Text(
                        'Aproveitamento geral',
                        style: TextStyle(color: AppColors.textMuted),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              ...disciplinas.whereType<Map>().map((item) {
                final accuracy =
                    (item['aproveitamento'] as num? ?? 0).toDouble();
                return Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                item['nome'] as String? ?? '',
                                style: const TextStyle(
                                  color: AppColors.forest,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                            Text(
                              '${accuracy.toStringAsFixed(1)}%',
                              style: const TextStyle(
                                color: AppColors.primary,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 9),
                        LinearProgressIndicator(
                          value: (accuracy / 100).clamp(0, 1),
                          minHeight: 7,
                          borderRadius: BorderRadius.circular(8),
                          color: AppColors.primary,
                          backgroundColor:
                              AppColors.primary.withValues(alpha: 0.12),
                        ),
                        const SizedBox(height: 7),
                        Text(
                          '${item['acertos']}/${item['total']} questões respondidas',
                          style: const TextStyle(
                            color: AppColors.textMuted,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              }),
            ],
          );
        },
      ),
    );
  }
}
