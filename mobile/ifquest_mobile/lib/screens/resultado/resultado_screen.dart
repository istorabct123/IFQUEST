import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_colors.dart';
import '../../models/quiz.dart';
import '../common/placeholder_screen.dart';

class ResultadoScreen extends StatelessWidget {
  const ResultadoScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final extra = GoRouterState.of(context).extra;
    if (extra is! QuizResult) {
      return const Scaffold(
        body: PlaceholderScreen(
          title: 'Resultado',
          message: 'Nenhum resultado de quiz disponível.',
        ),
      );
    }

    final result = extra;
    return Scaffold(
      appBar: AppBar(title: const Text('Resultado oficial')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
        children: [
          Container(
            padding: const EdgeInsets.all(24),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [AppColors.forest, AppColors.primary],
              ),
              borderRadius: BorderRadius.circular(26),
            ),
            child: Column(
              children: [
                const Icon(
                  Icons.emoji_events_rounded,
                  color: AppColors.accent,
                  size: 54,
                ),
                const SizedBox(height: 8),
                const Text(
                  'Sessão concluída!',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 21,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '${result.aproveitamento.toStringAsFixed(1)}%',
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 42,
                    fontWeight: FontWeight.w900,
                  ),
                ),
                const Text(
                  'aproveitamento',
                  style: TextStyle(color: Color(0xFFD8F5E5)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          Row(
            children: [
              Expanded(
                child: _ResultMetric(
                  icon: Icons.check_circle_outline_rounded,
                  label: 'Acertos',
                  value: '${result.acertos}/${result.total}',
                  color: AppColors.primary,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _ResultMetric(
                  icon: Icons.highlight_off_rounded,
                  label: 'Erros',
                  value: '${result.erros}',
                  color: AppColors.error,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          _ResultMetric(
            icon: Icons.stars_rounded,
            label: 'Pontuação recebida',
            value: '${result.pontuacao} XP',
            color: AppColors.accentDark,
          ),
          if (result.nota != null) ...[
            const SizedBox(height: 10),
            _ResultMetric(
              icon: Icons.school_outlined,
              label: 'Nota da sessão',
              value: result.nota!.toStringAsFixed(1),
              color: const Color(0xFF1687E8),
            ),
          ],
          const SizedBox(height: 20),
          ElevatedButton.icon(
            onPressed: () => context.go('/disciplinas'),
            icon: const Icon(Icons.refresh_rounded),
            label: const Text('Praticar mais questões'),
          ),
          const SizedBox(height: 8),
          TextButton(
            onPressed: () => context.go('/home'),
            child: const Text('Voltar ao início'),
          ),
        ],
      ),
    );
  }
}

class _ResultMetric extends StatelessWidget {
  const _ResultMetric({
    required this.icon,
    required this.label,
    required this.value,
    required this.color,
  });

  final IconData icon;
  final String label;
  final String value;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(icon, color: color, size: 24),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                label,
                style: const TextStyle(
                  color: AppColors.textMuted,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            Text(
              value,
              style: const TextStyle(
                color: AppColors.forest,
                fontWeight: FontWeight.w800,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
