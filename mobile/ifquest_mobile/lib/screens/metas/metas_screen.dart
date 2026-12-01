import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../services/api_service.dart';
import '../../services/student_service.dart';
import '../common/placeholder_screen.dart';

class MetasScreen extends StatefulWidget {
  const MetasScreen({super.key});

  @override
  State<MetasScreen> createState() => _MetasScreenState();
}

class _MetasScreenState extends State<MetasScreen> {
  late Future<List<Map<String, dynamic>>> _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future = StudentService(context.read<ApiService>()).metas();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Metas')),
      body: FutureBuilder<List<Map<String, dynamic>>>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PlaceholderScreen(
              title: 'Metas',
              message: context
                  .read<ApiService>()
                  .parseError(snapshot.error!)
                  .message,
            );
          }
          final metas = snapshot.data ?? [];
          if (metas.isEmpty) {
            return const PlaceholderScreen(
              title: 'Metas',
              message: 'Nenhuma meta cadastrada.',
            );
          }
          return ListView(
            padding: const EdgeInsets.all(20),
            children: metas.map((meta) {
              final disciplina =
                  meta['disciplina'] as Map<String, dynamic>? ?? {};
              return Card(
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: AppColors.primary.withValues(alpha: 0.1),
                    child: const Icon(
                      Icons.flag_rounded,
                      color: AppColors.primary,
                    ),
                  ),
                  title: Text(
                    disciplina['nome'] as String? ?? 'Disciplina',
                    style: const TextStyle(
                      color: AppColors.forest,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  subtitle: Text('Nota-alvo: ${meta['nota_alvo']}'),
                  trailing: Icon(
                    meta['concluida'] == true
                        ? Icons.check_circle_rounded
                        : Icons.track_changes_rounded,
                    color: meta['concluida'] == true
                        ? AppColors.primary
                        : AppColors.accentDark,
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
