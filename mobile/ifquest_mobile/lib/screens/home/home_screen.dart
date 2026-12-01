import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../providers/auth_provider.dart';
import '../../widgets/app_bottom_navigation.dart';
import '../../widgets/app_brand.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final profile = context.watch<AuthProvider>().profile;

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        title: const Row(
          children: [
            AppBrand(compact: true),
            SizedBox(width: 10),
            Text('IFQUEST'),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Perfil',
            onPressed: () => context.go('/perfil'),
            icon: const Icon(Icons.person_outline_rounded),
          ),
        ],
      ),
      body: profile == null
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
              children: [
                Container(
                  padding: const EdgeInsets.all(22),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: [AppColors.forest, AppColors.primary],
                    ),
                    borderRadius: BorderRadius.circular(26),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Olá, ${profile.username}!',
                        style:
                            Theme.of(context).textTheme.headlineSmall?.copyWith(
                                  color: Colors.white,
                                  fontWeight: FontWeight.w800,
                                ),
                      ),
                      const SizedBox(height: 5),
                      const Text(
                        'Cada questão é um passo a mais na sua jornada.',
                        style: TextStyle(color: Color(0xFFD8F5E5)),
                      ),
                      const SizedBox(height: 18),
                      ElevatedButton.icon(
                        onPressed: () => context.go('/disciplinas'),
                        icon: const Icon(Icons.play_arrow_rounded),
                        label: const Text('Continuar aprendendo'),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: Colors.white,
                          foregroundColor: AppColors.forest,
                          minimumSize: const Size.fromHeight(48),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 22),
                Text(
                  'Seu progresso',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 12),
                Row(
                  children: [
                    Expanded(
                      child: _ProfileMetric(
                        icon: Icons.stars_rounded,
                        color: AppColors.accentDark,
                        value: '${profile.pontuacaoTotal}',
                        label: 'Pontos XP',
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _ProfileMetric(
                        icon: Icons.favorite_rounded,
                        color: AppColors.error,
                        value: '${profile.vidas}',
                        label: 'Vidas',
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _ProfileMetric(
                        icon: Icons.local_fire_department_rounded,
                        color: AppColors.accentDark,
                        value: '${profile.diasSeguidos}',
                        label: 'Dias seguidos',
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 24),
                Text(
                  'Explore o IFQUEST',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 12),
                GridView.count(
                  crossAxisCount: 2,
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  crossAxisSpacing: 12,
                  mainAxisSpacing: 12,
                  childAspectRatio: 1.65,
                  children: const [
                    _QuickLink(
                      title: 'Disciplinas',
                      subtitle: 'Pratique questões',
                      icon: Icons.menu_book_rounded,
                      route: '/disciplinas',
                      color: AppColors.primary,
                    ),
                    _QuickLink(
                      title: 'Trilhas',
                      subtitle: 'Siga sua jornada',
                      icon: Icons.route_rounded,
                      route: '/trilhas',
                      color: Color(0xFF1687E8),
                    ),
                    _QuickLink(
                      title: 'Ranking',
                      subtitle: 'Veja sua posição',
                      icon: Icons.emoji_events_rounded,
                      route: '/ranking',
                      color: AppColors.accentDark,
                    ),
                    _QuickLink(
                      title: 'Conquistas',
                      subtitle: 'Acompanhe medalhas',
                      icon: Icons.military_tech_rounded,
                      route: '/conquistas',
                      color: Color(0xFF8A58D6),
                    ),
                    _QuickLink(
                      title: 'Desempenho',
                      subtitle: 'Confira seus resultados',
                      icon: Icons.query_stats_rounded,
                      route: '/desempenho',
                      color: Color(0xFF159C9C),
                    ),
                    _QuickLink(
                      title: 'Metas',
                      subtitle: 'Acompanhe seus objetivos',
                      icon: Icons.flag_rounded,
                      route: '/metas',
                      color: Color(0xFFD84C72),
                    ),
                  ],
                ),
              ],
            ),
      bottomNavigationBar: const AppBottomNavigation(
        currentLocation: '/home',
      ),
    );
  }
}

class _ProfileMetric extends StatelessWidget {
  const _ProfileMetric({
    required this.icon,
    required this.color,
    required this.value,
    required this.label,
  });

  final IconData icon;
  final Color color;
  final String value;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 14, horizontal: 8),
        child: Column(
          children: [
            Icon(icon, color: color, size: 22),
            const SizedBox(height: 6),
            Text(
              value,
              style: const TextStyle(
                color: AppColors.forest,
                fontSize: 17,
                fontWeight: FontWeight.w800,
              ),
            ),
            const SizedBox(height: 2),
            Text(
              label,
              textAlign: TextAlign.center,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: AppColors.textMuted,
                fontSize: 10,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _QuickLink extends StatelessWidget {
  const _QuickLink({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.route,
    required this.color,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final String route;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: () => context.go(route),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: color.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(13),
                ),
                child: Icon(icon, color: color, size: 22),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: AppColors.forest,
                        fontWeight: FontWeight.w800,
                        fontSize: 13,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      subtitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: AppColors.textMuted,
                        fontSize: 10,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
