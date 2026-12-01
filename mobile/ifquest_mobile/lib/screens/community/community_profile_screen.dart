import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../models/community.dart';
import '../../services/api_service.dart';
import '../../services/community_service.dart';
import 'community_screen.dart';
import '../common/placeholder_screen.dart';

class CommunityProfileScreen extends StatefulWidget {
  const CommunityProfileScreen({super.key, required this.studentId});

  final int studentId;

  @override
  State<CommunityProfileScreen> createState() => _CommunityProfileScreenState();
}

class _CommunityProfileScreenState extends State<CommunityProfileScreen> {
  Future<CommunityStudent>? _future;
  bool _updatingFollow = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= _loadProfile();
  }

  Future<CommunityStudent> _loadProfile() {
    return CommunityService(context.read<ApiService>())
        .profile(widget.studentId);
  }

  Future<void> _toggleFollow(CommunityStudent student) async {
    setState(() => _updatingFollow = true);
    try {
      final service = CommunityService(context.read<ApiService>());
      if (student.follows) {
        await service.unfollow(student.id);
      } else {
        await service.follow(student.id);
      }
      if (!mounted) return;
      setState(() {
        _future = _loadProfile();
        _updatingFollow = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _updatingFollow = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(context.read<ApiService>().parseError(error).message),
        ),
      );
    }
  }

  Future<void> _block(CommunityStudent student) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Bloquear perfil?'),
        content: const Text(
          'O perfil deixará de aparecer para você, e as conexões entre '
          'ambas as contas serão removidas.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Bloquear'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await CommunityService(context.read<ApiService>()).block(student.id);
      if (mounted) context.go('/community');
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(context.read<ApiService>().parseError(error).message),
        ),
      );
    }
  }

  Future<void> _report(CommunityStudent student) async {
    final report = await showDialog<({String reason, String details})>(
      context: context,
      builder: (context) => const _ReportProfileDialog(),
    );
    if (report == null || !mounted) return;
    try {
      await CommunityService(context.read<ApiService>())
          .report(student.id, reason: report.reason, details: report.details);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Denúncia enviada para análise.')),
      );
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(context.read<ApiService>().parseError(error).message),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Perfil público'),
        actions: [
          FutureBuilder<CommunityStudent>(
            future: _future,
            builder: (context, snapshot) {
              if (!snapshot.hasData || snapshot.data!.isSelf) {
                return const SizedBox.shrink();
              }
              final student = snapshot.data!;
              return PopupMenuButton<String>(
                onSelected: (action) {
                  if (action == 'report') _report(student);
                  if (action == 'block') _block(student);
                },
                itemBuilder: (context) => const [
                  PopupMenuItem(
                    value: 'report',
                    child: ListTile(
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.flag_outlined),
                      title: Text('Denunciar perfil'),
                    ),
                  ),
                  PopupMenuItem(
                    value: 'block',
                    child: ListTile(
                      contentPadding: EdgeInsets.zero,
                      leading: Icon(Icons.block_outlined),
                      title: Text('Bloquear perfil'),
                    ),
                  ),
                ],
              );
            },
          ),
        ],
      ),
      body: FutureBuilder<CommunityStudent>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PlaceholderScreen(
              title: 'Perfil indisponível',
              message: context
                  .read<ApiService>()
                  .parseError(snapshot.error!)
                  .message,
            );
          }
          final student = snapshot.data!;
          return ListView(
            padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(22),
                  child: Column(
                    children: [
                      CommunityStudentAvatar(name: student.name, radius: 42),
                      const SizedBox(height: 12),
                      Text(
                        student.name,
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineSmall,
                      ),
                      const SizedBox(height: 3),
                      Text(
                        '@${student.username}',
                        style: const TextStyle(color: AppColors.textMuted),
                      ),
                      const SizedBox(height: 18),
                      if (!student.isSelf)
                        ElevatedButton.icon(
                          onPressed: _updatingFollow
                              ? null
                              : () => _toggleFollow(student),
                          icon: Icon(
                            student.follows
                                ? Icons.person_remove_alt_1_rounded
                                : Icons.person_add_alt_1_rounded,
                          ),
                          label: Text(
                            student.follows ? 'Deixar de seguir' : 'Seguir',
                          ),
                        ),
                      if (student.statsVisible) ...[
                        const SizedBox(height: 18),
                        Row(
                          children: [
                            _ProfileStat(
                              icon: Icons.military_tech_outlined,
                              label: 'Nível',
                              value: '${student.level ?? 1}',
                            ),
                            _ProfileStat(
                              icon: Icons.stars_rounded,
                              label: 'Pontuação',
                              value: '${student.score ?? 0} XP',
                            ),
                            _ProfileStat(
                              icon: Icons.question_answer_outlined,
                              label: 'Questões',
                              value:
                                  '${student.stats['questoes_respondidas'] ?? 0}',
                            ),
                          ],
                        ),
                      ] else ...[
                        const SizedBox(height: 12),
                        const Text(
                          'As estatísticas de aprendizagem deste perfil são privadas.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: AppColors.textMuted),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
              if (student.statsVisible) ...[
                const SizedBox(height: 12),
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(17),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.query_stats_rounded,
                          color: AppColors.primary,
                        ),
                        const SizedBox(width: 12),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'Aproveitamento',
                                style: TextStyle(
                                  color: AppColors.textMuted,
                                  fontSize: 12,
                                ),
                              ),
                              const SizedBox(height: 4),
                              LinearProgressIndicator(
                                value:
                                    ((student.stats['aproveitamento'] as num? ??
                                                0) /
                                            100)
                                        .clamp(0, 1),
                                minHeight: 8,
                                borderRadius: BorderRadius.circular(8),
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 12),
                        Text(
                          '${student.stats['aproveitamento'] ?? 0}%',
                          style: const TextStyle(
                            color: AppColors.primary,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 12),
              Row(
                children: [
                  Expanded(
                    child: _RelationCard(
                      label: 'Seguidores',
                      value: student.followers,
                      onTap: () => context.push<void>(
                        '/community/students/${student.id}/followers',
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: _RelationCard(
                      label: 'Seguindo',
                      value: student.following,
                      onTap: () => context.push<void>(
                        '/community/students/${student.id}/following',
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      'Conquistas',
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ),
                  if (student.achievementsVisible)
                    TextButton(
                      onPressed: () => context.push<void>(
                        '/community/students/${student.id}/achievements',
                        extra: student,
                      ),
                      child: const Text('Ver todas'),
                    ),
                ],
              ),
              if (!student.achievementsVisible)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Text(
                      'As conquistas deste perfil são privadas.',
                      style: TextStyle(color: AppColors.textMuted),
                    ),
                  ),
                )
              else if (student.achievements.isEmpty)
                const Card(
                  child: Padding(
                    padding: EdgeInsets.all(16),
                    child: Text(
                      'Nenhuma conquista desbloqueada ainda.',
                      style: TextStyle(color: AppColors.textMuted),
                    ),
                  ),
                )
              else
                ...student.achievements
                    .take(3)
                    .map(
                      (achievement) => Card(
                        child: ListTile(
                          leading: Text(
                            achievement['icone'] as String? ?? '🏅',
                            style: const TextStyle(fontSize: 24),
                          ),
                          title: Text(
                            achievement['nome'] as String? ?? '',
                            style: const TextStyle(
                              color: AppColors.forest,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          subtitle: Text(
                            achievement['descricao'] as String? ?? '',
                          ),
                        ),
                      ),
                    ),
            ],
          );
        },
      ),
    );
  }
}

class _ProfileStat extends StatelessWidget {
  const _ProfileStat({
    required this.icon,
    required this.label,
    required this.value,
  });

  final IconData icon;
  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        children: [
          Icon(icon, color: AppColors.primary),
          const SizedBox(height: 7),
          Text(
            value,
            textAlign: TextAlign.center,
            style: const TextStyle(
              color: AppColors.forest,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            label,
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.textMuted, fontSize: 10),
          ),
        ],
      ),
    );
  }
}

class _RelationCard extends StatelessWidget {
  const _RelationCard({
    required this.label,
    required this.value,
    required this.onTap,
  });

  final String label;
  final int value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Expanded(
                child: Text(
                  label,
                  style: const TextStyle(
                    color: AppColors.textMuted,
                    fontSize: 12,
                  ),
                ),
              ),
              Text(
                '$value',
                style: const TextStyle(
                  color: AppColors.forest,
                  fontWeight: FontWeight.w800,
                ),
              ),
              const Icon(
                Icons.chevron_right_rounded,
                color: AppColors.textMuted,
                size: 18,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class CommunityRelationsScreen extends StatefulWidget {
  const CommunityRelationsScreen({
    super.key,
    required this.studentId,
    required this.relation,
  });

  final int studentId;
  final String relation;

  @override
  State<CommunityRelationsScreen> createState() =>
      _CommunityRelationsScreenState();
}

class _CommunityRelationsScreenState extends State<CommunityRelationsScreen> {
  Future<CommunityPage>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= CommunityService(context.read<ApiService>())
        .relations(widget.studentId, relation: widget.relation);
  }

  @override
  Widget build(BuildContext context) {
    final title = widget.relation == 'followers' ? 'Seguidores' : 'Seguindo';
    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: FutureBuilder<CommunityPage>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PlaceholderScreen(
              title: title,
              message: context
                  .read<ApiService>()
                  .parseError(snapshot.error!)
                  .message,
            );
          }
          final students = snapshot.data!.students;
          if (students.isEmpty) {
            return PlaceholderScreen(
              title: title,
              message: 'Nenhum perfil público nesta lista.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.all(20),
            itemCount: students.length,
            separatorBuilder: (_, _) => const SizedBox(height: 10),
            itemBuilder: (context, index) {
              final student = students[index];
              return Card(
                clipBehavior: Clip.antiAlias,
                child: ListTile(
                  onTap: () =>
                      context.push<void>('/community/students/${student.id}'),
                  leading: CommunityStudentAvatar(name: student.name),
                  title: Text(student.name),
                  subtitle: Text('@${student.username}'),
                  trailing: const Icon(Icons.chevron_right_rounded),
                ),
              );
            },
          );
        },
      ),
    );
  }
}

class CommunityAchievementsScreen extends StatelessWidget {
  const CommunityAchievementsScreen({super.key, required this.student});

  final CommunityStudent student;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Conquistas públicas')),
      body: student.achievementsVisible
          ? student.achievements.isEmpty
                ? const PlaceholderScreen(
                    title: 'Conquistas',
                    message: 'Nenhuma conquista desbloqueada ainda.',
                  )
                : ListView.separated(
                    padding: const EdgeInsets.all(20),
                    itemCount: student.achievements.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final achievement = student.achievements[index];
                      return Card(
                        child: ListTile(
                          leading: Text(
                            achievement['icone'] as String? ?? '🏅',
                            style: const TextStyle(fontSize: 24),
                          ),
                          title: Text(achievement['nome'] as String? ?? ''),
                          subtitle: Text(
                            achievement['descricao'] as String? ?? '',
                          ),
                        ),
                      );
                    },
                  )
          : const PlaceholderScreen(
              title: 'Conquistas',
              message: 'As conquistas deste perfil são privadas.',
            ),
    );
  }
}

class _ReportProfileDialog extends StatefulWidget {
  const _ReportProfileDialog();

  @override
  State<_ReportProfileDialog> createState() => _ReportProfileDialogState();
}

class _ReportProfileDialogState extends State<_ReportProfileDialog> {
  String _reason = 'spam';
  final _detailsController = TextEditingController();

  @override
  void dispose() {
    _detailsController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Denunciar perfil'),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          DropdownButtonFormField<String>(
            initialValue: _reason,
            decoration: const InputDecoration(labelText: 'Motivo'),
            items: const [
              DropdownMenuItem(value: 'spam', child: Text('Spam')),
              DropdownMenuItem(value: 'assedio', child: Text('Assédio')),
              DropdownMenuItem(
                value: 'conteudo',
                child: Text('Conteúdo impróprio'),
              ),
              DropdownMenuItem(value: 'outro', child: Text('Outro')),
            ],
            onChanged: (value) {
              if (value != null) setState(() => _reason = value);
            },
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _detailsController,
            maxLength: 1000,
            maxLines: 3,
            decoration: const InputDecoration(
              labelText: 'Detalhes (opcional)',
              alignLabelWithHint: true,
            ),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancelar'),
        ),
        FilledButton(
          onPressed: () => Navigator.pop(context, (
            reason: _reason,
            details: _detailsController.text.trim(),
          )),
          child: const Text('Enviar denúncia'),
        ),
      ],
    );
  }
}
