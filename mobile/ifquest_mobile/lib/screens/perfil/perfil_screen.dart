import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../widgets/app_bottom_navigation.dart';
import '../../widgets/community_privacy_settings.dart';
import '../../providers/auth_provider.dart';

class PerfilScreen extends StatelessWidget {
  const PerfilScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final profile = auth.profile;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Perfil'),
        automaticallyImplyLeading: false,
      ),
      body: profile == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(20),
              children: [
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(22),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.center,
                      children: [
                        CircleAvatar(
                          radius: 34,
                          backgroundColor: AppColors.primary.withValues(
                            alpha: 0.12,
                          ),
                          child: Text(
                            profile.username.isEmpty
                                ? '?'
                                : profile.username[0].toUpperCase(),
                            style: const TextStyle(
                              color: AppColors.primary,
                              fontSize: 26,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                        ),
                        const SizedBox(height: 12),
                        Text(
                          profile.username,
                          style: Theme.of(context).textTheme.titleLarge,
                        ),
                        Text(
                          'Matrícula: ${profile.matricula}',
                          style: const TextStyle(color: AppColors.textMuted),
                        ),
                        Text(
                          'Curso: ${profile.curso}',
                          style: const TextStyle(color: AppColors.textMuted),
                        ),
                        const SizedBox(height: 20),
                        Row(
                          children: [
                            _ProfileStat(
                              icon: Icons.stars_rounded,
                              value: '${profile.pontuacaoTotal} XP',
                              label: 'Pontos',
                            ),
                            _ProfileStat(
                              icon: Icons.favorite_rounded,
                              value: '${profile.vidas}',
                              label: 'Vidas',
                            ),
                            _ProfileStat(
                              icon: Icons.local_fire_department_rounded,
                              value: '${profile.diasSeguidos}',
                              label: 'Sequência',
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                const CommunityPrivacySettings(),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: () => context.go('/community'),
                  icon: const Icon(Icons.groups_outlined),
                  label: const Text('Explorar comunidade'),
                ),
                const SizedBox(height: 12),
                OutlinedButton(
                  onPressed: () async {
                    final controller = TextEditingController(
                      text: profile.curso,
                    );
                    final curso = await showDialog<String>(
                      context: context,
                      builder: (dialogContext) => AlertDialog(
                        title: const Text('Editar curso'),
                        content: TextField(
                          controller: controller,
                          decoration: const InputDecoration(labelText: 'Curso'),
                        ),
                        actions: [
                          TextButton(
                            onPressed: () => Navigator.pop(dialogContext),
                            child: const Text('Cancelar'),
                          ),
                          ElevatedButton(
                            onPressed: () => Navigator.pop(
                              dialogContext,
                              controller.text.trim(),
                            ),
                            child: const Text('Salvar'),
                          ),
                        ],
                      ),
                    );
                    if (curso == null) return;
                    if (!context.mounted) return;
                    await context.read<AuthProvider>().updateProfile(
                      curso: curso,
                    );
                  },
                  child: const Text('Editar curso'),
                ),
                const SizedBox(height: 12),
                ElevatedButton(
                  onPressed: () async {
                    await context.read<AuthProvider>().logout();
                    if (context.mounted) context.go('/login');
                  },
                  child: const Text('Encerrar sessão'),
                ),
              ],
            ),
      bottomNavigationBar: const AppBottomNavigation(
        currentLocation: '/perfil',
      ),
    );
  }
}

class _ProfileStat extends StatelessWidget {
  const _ProfileStat({
    required this.icon,
    required this.value,
    required this.label,
  });

  final IconData icon;
  final String value;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        children: [
          Icon(icon, color: AppColors.primary),
          const SizedBox(height: 6),
          Text(
            value,
            style: const TextStyle(
              color: AppColors.forest,
              fontWeight: FontWeight.w800,
            ),
          ),
          Text(
            label,
            style: const TextStyle(color: AppColors.textMuted, fontSize: 11),
          ),
        ],
      ),
    );
  }
}
