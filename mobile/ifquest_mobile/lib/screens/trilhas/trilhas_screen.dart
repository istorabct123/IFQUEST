import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../models/conteudo.dart';
import '../../models/disciplina.dart';
import '../../services/api_service.dart';
import '../../services/content_service.dart';
import '../../widgets/app_bottom_navigation.dart';
import '../common/placeholder_screen.dart';

class TrilhasScreen extends StatefulWidget {
  const TrilhasScreen({super.key});

  @override
  State<TrilhasScreen> createState() => _TrilhasScreenState();
}

class _TrilhasScreenState extends State<TrilhasScreen> {
  Future<List<Trilha>>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= ContentService(context.read<ApiService>()).trilhas();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: FutureBuilder<List<Trilha>>(
          future: _future,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError) {
              return PlaceholderScreen(
                title: 'Jornadas de aprendizagem',
                message: context
                    .read<ApiService>()
                    .parseError(snapshot.error!)
                    .message,
              );
            }
            final trails = snapshot.data ?? [];
            if (trails.isEmpty) {
              return const PlaceholderScreen(
                title: 'Jornadas de aprendizagem',
                message: 'Nenhuma trilha cadastrada.',
              );
            }
            return ListView(
              padding: const EdgeInsets.fromLTRB(20, 24, 20, 24),
              children: [
                Text(
                  'Trilhas de conhecimento',
                  style: Theme.of(context).textTheme.headlineMedium,
                ),
                const SizedBox(height: 6),
                const Text(
                  'Avance etapa por etapa, no seu ritmo.',
                  style: TextStyle(color: AppColors.textMuted),
                ),
                const SizedBox(height: 18),
                ...trails.map(
                  (trail) => Padding(
                    padding: const EdgeInsets.only(bottom: 16),
                    child: _TrailJourney(trail: trail),
                  ),
                ),
              ],
            );
          },
        ),
      ),
      bottomNavigationBar: const AppBottomNavigation(
        currentLocation: '/trilhas',
      ),
    );
  }
}

class _TrailJourney extends StatelessWidget {
  const _TrailJourney({required this.trail});

  final Trilha trail;

  @override
  Widget build(BuildContext context) {
    final completedIds = trail.conteudos
        .where(
          (content) => content.progresso?['situacao'] == 'concluido',
        )
        .map((content) => content.id)
        .toSet();
    final completedCount = completedIds.length;
    final totalCount = trail.conteudos.length;
    final progress = totalCount == 0 ? 0.0 : completedCount / totalCount;
    final color = AppColors.subjectPalette[trail.id % AppColors.subjectPalette.length];

    return Card(
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                colors: [color.withValues(alpha: 0.16), Colors.white],
              ),
            ),
            child: Row(
              children: [
                Container(
                  width: 54,
                  height: 54,
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(17),
                  ),
                  child: Icon(Icons.route_outlined, color: color, size: 28),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        trail.nome,
                        style: Theme.of(context).textTheme.titleLarge,
                      ),
                      if (trail.descricao.isNotEmpty) ...[
                        const SizedBox(height: 3),
                        Text(
                          trail.descricao,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            color: AppColors.textMuted,
                            fontSize: 13,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(18, 8, 18, 18),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      '$completedCount de $totalCount etapas concluídas',
                      style: const TextStyle(
                        color: AppColors.textMuted,
                        fontWeight: FontWeight.w600,
                        fontSize: 12,
                      ),
                    ),
                    Text(
                      '${(progress * 100).round()}%',
                      style: TextStyle(
                        color: color,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                ClipRRect(
                  borderRadius: BorderRadius.circular(8),
                  child: LinearProgressIndicator(
                    value: progress,
                    minHeight: 8,
                    color: color,
                    backgroundColor: color.withValues(alpha: 0.13),
                  ),
                ),
                if (trail.conteudos.isNotEmpty) ...[
                  const SizedBox(height: 14),
                  ...trail.conteudos.map(
                    (content) => _TrailStep(
                      content: content,
                      completedIds: completedIds,
                      color: color,
                      isLast: content == trail.conteudos.last,
                    ),
                  ),
                ],
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: trail.totalQuestoes == 0
                      ? null
                      : () => context.push<void>(
                            '/quiz',
                            extra: Disciplina(
                              id: trail.id,
                              nome: trail.nome,
                              descricao: trail.descricao,
                              totalQuestoes: trail.totalQuestoes,
                            ),
                          ),
                  icon: const Icon(Icons.play_arrow_rounded),
                  label: Text(
                    trail.totalQuestoes > 0
                        ? 'Praticar questões'
                        : 'Questões indisponíveis',
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _TrailStep extends StatelessWidget {
  const _TrailStep({
    required this.content,
    required this.completedIds,
    required this.color,
    required this.isLast,
  });

  final ConteudoTrilha content;
  final Set<int> completedIds;
  final Color color;
  final bool isLast;

  @override
  Widget build(BuildContext context) {
    final completed = content.progresso?['situacao'] == 'concluido';
    final inProgress = content.progresso?['situacao'] == 'em_andamento';
    final blocked = content.prerequisito != null &&
        !completedIds.contains(content.prerequisito);
    final stepColor = blocked ? AppColors.textMuted : color;
    final icon = completed
        ? Icons.check_circle_rounded
        : blocked
            ? Icons.lock_outline_rounded
            : inProgress
                ? Icons.play_circle_outline_rounded
                : Icons.radio_button_unchecked_rounded;
    final state = completed
        ? 'Concluída'
        : blocked
            ? 'Bloqueada'
            : inProgress
                ? 'Em andamento'
                : 'Disponível';

    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            width: 30,
            child: Column(
              children: [
                Icon(icon, color: stepColor, size: 21),
                if (!isLast)
                  Expanded(
                    child: Container(
                      width: 2,
                      color: AppColors.border,
                      margin: const EdgeInsets.symmetric(vertical: 3),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(bottom: 14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    content.titulo,
                    style: const TextStyle(
                      color: AppColors.text,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    state,
                    style: TextStyle(
                      color: stepColor,
                      fontSize: 12,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
