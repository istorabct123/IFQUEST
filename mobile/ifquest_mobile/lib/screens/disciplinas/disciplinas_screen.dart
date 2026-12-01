import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_colors.dart';
import '../../models/disciplina.dart';
import '../../services/api_service.dart';
import '../../services/content_service.dart';
import '../../services/student_service.dart';
import '../../widgets/app_bottom_navigation.dart';
import '../common/placeholder_screen.dart';

typedef _DisciplineData = ({
  List<Disciplina> disciplines,
  Map<int, Map<String, dynamic>> performance,
});

class DisciplinasScreen extends StatefulWidget {
  const DisciplinasScreen({super.key});

  @override
  State<DisciplinasScreen> createState() => _DisciplinasScreenState();
}

class _DisciplinasScreenState extends State<DisciplinasScreen> {
  Future<_DisciplineData>? _future;
  String _filter = 'Todas';
  int? _pressedId;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadData();
  }

  Future<_DisciplineData> _loadData() async {
    final api = context.read<ApiService>();
    final results = await Future.wait<Object>([
      ContentService(api).disciplinas(),
      StudentService(api).desempenho(),
    ]);
    final performanceData =
        Map<String, dynamic>.from(results[1] as Map);
    final performanceById = <int, Map<String, dynamic>>{};
    for (final item
        in performanceData['por_disciplina'] as List<dynamic>? ?? []) {
      if (item is Map) {
        final performance = Map<String, dynamic>.from(item);
        final id = performance['disciplina_id'];
        if (id is int) performanceById[id] = performance;
      }
    }
    return (
      disciplines: results[0] as List<Disciplina>,
      performance: performanceById,
    );
  }

  Future<void> _selectDiscipline(Disciplina discipline) async {
    setState(() => _pressedId = discipline.id);
    await Future<void>.delayed(const Duration(milliseconds: 110));
    if (!mounted) return;
    setState(() => _pressedId = null);
    await context.push<void>('/quiz', extra: discipline);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: FutureBuilder<_DisciplineData>(
          future: _future,
          builder: (context, snapshot) {
            if (snapshot.connectionState == ConnectionState.waiting) {
              return const Center(child: CircularProgressIndicator());
            }
            if (snapshot.hasError) {
              return PlaceholderScreen(
                title: 'Disciplinas',
                message: context
                    .read<ApiService>()
                    .parseError(snapshot.error!)
                    .message,
              );
            }
            final data = snapshot.data!;
            if (data.disciplines.isEmpty) {
              return const PlaceholderScreen(
                title: 'Disciplinas',
                message: 'Nenhuma disciplina cadastrada.',
              );
            }

            final filtered = data.disciplines.where((discipline) {
              final performance =
                  data.performance[discipline.id]?['total'] as num? ?? 0;
              return switch (_filter) {
                'Com questões' => discipline.totalQuestoes > 0,
                'Estudadas' => performance > 0,
                _ => true,
              };
            }).toList();

            return LayoutBuilder(
              builder: (context, constraints) {
                final columns = constraints.maxWidth >= 760
                    ? 3
                    : constraints.maxWidth >= 390
                        ? 2
                        : 1;
                return CustomScrollView(
                  slivers: [
                    SliverPadding(
                      padding: const EdgeInsets.fromLTRB(20, 24, 20, 12),
                      sliver: SliverToBoxAdapter(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Disciplinas',
                              style:
                                  Theme.of(context).textTheme.headlineMedium,
                            ),
                            const SizedBox(height: 6),
                            const Text(
                              'Escolha uma matéria e comece uma nova jornada.',
                              style: TextStyle(color: AppColors.textMuted),
                            ),
                            const SizedBox(height: 18),
                            Wrap(
                              spacing: 8,
                              children: ['Todas', 'Com questões', 'Estudadas']
                                  .map(
                                    (filter) => ChoiceChip(
                                      label: Text(filter),
                                      selected: _filter == filter,
                                      onSelected: (_) =>
                                          setState(() => _filter = filter),
                                      selectedColor: AppColors.primary
                                          .withValues(alpha: 0.14),
                                      labelStyle: TextStyle(
                                        color: _filter == filter
                                            ? AppColors.primaryDark
                                            : AppColors.textMuted,
                                        fontWeight: FontWeight.w700,
                                      ),
                                    ),
                                  )
                                  .toList(),
                            ),
                            const SizedBox(height: 16),
                          ],
                        ),
                      ),
                    ),
                    if (filtered.isEmpty)
                      const SliverFillRemaining(
                        hasScrollBody: false,
                        child: Center(
                          child: Padding(
                            padding: EdgeInsets.all(24),
                            child: Text(
                              'Nenhuma disciplina corresponde a este filtro.',
                              textAlign: TextAlign.center,
                              style: TextStyle(color: AppColors.textMuted),
                            ),
                          ),
                        ),
                      )
                    else
                      SliverPadding(
                        padding: const EdgeInsets.fromLTRB(20, 0, 20, 24),
                        sliver: SliverGrid(
                          gridDelegate:
                              SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: columns,
                            crossAxisSpacing: 12,
                            mainAxisSpacing: 12,
                            childAspectRatio: columns == 1 ? 2.0 : 0.88,
                          ),
                          delegate: SliverChildBuilderDelegate(
                            (context, index) {
                              final discipline = filtered[index];
                              final performance =
                                  data.performance[discipline.id];
                              final answers =
                                  performance?['total'] as num? ?? 0;
                              final accuracy =
                                  performance?['aproveitamento'] as num? ?? 0;
                              final color = AppColors.subjectPalette[
                                  data.disciplines.indexOf(discipline) %
                                      AppColors.subjectPalette.length];
                              return _DisciplineCard(
                                discipline: discipline,
                                color: color,
                                answers: answers.toInt(),
                                accuracy: accuracy.toDouble(),
                                pressed: _pressedId == discipline.id,
                                onTap: discipline.totalQuestoes == 0
                                    ? null
                                    : () => _selectDiscipline(discipline),
                              );
                            },
                            childCount: filtered.length,
                          ),
                        ),
                      ),
                  ],
                );
              },
            );
          },
        ),
      ),
      bottomNavigationBar: const AppBottomNavigation(
        currentLocation: '/disciplinas',
      ),
    );
  }
}

class _DisciplineCard extends StatelessWidget {
  const _DisciplineCard({
    required this.discipline,
    required this.color,
    required this.answers,
    required this.accuracy,
    required this.pressed,
    required this.onTap,
  });

  final Disciplina discipline;
  final Color color;
  final int answers;
  final double accuracy;
  final bool pressed;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final icon = _iconFor(discipline.nome);
    final available = discipline.totalQuestoes > 0;

    return AnimatedScale(
      scale: pressed ? 0.97 : 1,
      duration: const Duration(milliseconds: 110),
      curve: Curves.easeOut,
      child: Card(
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(20),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 180),
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  color.withValues(alpha: available ? 0.11 : 0.05),
                  AppColors.surface,
                ],
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Container(
                      width: 48,
                      height: 48,
                      decoration: BoxDecoration(
                        color: color.withValues(alpha: 0.14),
                        borderRadius: BorderRadius.circular(15),
                      ),
                      alignment: Alignment.center,
                      child: Icon(icon, color: color, size: 27),
                    ),
                    const Spacer(),
                    if (onTap != null)
                      Icon(Icons.arrow_forward_rounded,
                          color: color, size: 21)
                    else
                      Icon(Icons.lock_outline,
                          color: AppColors.textMuted, size: 20),
                  ],
                ),
                const Spacer(),
                Text(
                  discipline.nome,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        color: AppColors.forest,
                        fontWeight: FontWeight.w800,
                      ),
                ),
                const SizedBox(height: 5),
                Text(
                  available
                      ? '${discipline.totalQuestoes} questões disponíveis'
                      : 'Sem questões disponíveis',
                  style: const TextStyle(
                    color: AppColors.textMuted,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 12),
                if (answers > 0) ...[
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Text(
                        'Desempenho',
                        style: TextStyle(
                            color: AppColors.textMuted, fontSize: 11),
                      ),
                      Text(
                        '${accuracy.toStringAsFixed(0)}%',
                        style: TextStyle(
                          color: color,
                          fontSize: 12,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 5),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: LinearProgressIndicator(
                      value: (accuracy / 100).clamp(0, 1),
                      minHeight: 6,
                      color: color,
                      backgroundColor: color.withValues(alpha: 0.13),
                    ),
                  ),
                ] else
                  Text(
                    available ? 'Toque para começar' : 'Em breve',
                    style: TextStyle(
                      color: available ? color : AppColors.textMuted,
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  IconData _iconFor(String name) {
    final subject = name.toLowerCase();
    if (subject.contains('mat')) return Icons.calculate_outlined;
    if (subject.contains('portugu') || subject.contains('língua')) {
      return Icons.menu_book_outlined;
    }
    if (subject.contains('inform') || subject.contains('comput')) {
      return Icons.computer_outlined;
    }
    if (subject.contains('fís')) return Icons.science_outlined;
    if (subject.contains('quím')) return Icons.biotech_outlined;
    if (subject.contains('biol')) return Icons.eco_outlined;
    if (subject.contains('hist')) return Icons.account_balance_outlined;
    return Icons.auto_stories_outlined;
  }
}
