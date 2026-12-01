import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../models/community.dart';
import '../../services/api_service.dart';
import '../../services/community_service.dart';
import '../../widgets/app_bottom_navigation.dart';
import '../common/placeholder_screen.dart';

class CommunityScreen extends StatefulWidget {
  const CommunityScreen({super.key});

  @override
  State<CommunityScreen> createState() => _CommunityScreenState();
}

class _CommunityScreenState extends State<CommunityScreen> {
  final TextEditingController _searchController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  Timer? _searchDebounce;
  List<CommunityStudent> _students = [];
  bool _loading = true;
  bool _loadingMore = false;
  bool _hasMore = false;
  String? _error;
  int _page = 1;
  int _requestId = 0;
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_started) {
      _started = true;
      _load(reset: true);
    }
  }

  @override
  void initState() {
    super.initState();
    _searchController.addListener(_onSearchChanged);
    _scrollController.addListener(_onScroll);
  }

  @override
  void dispose() {
    _searchDebounce?.cancel();
    _searchController
      ..removeListener(_onSearchChanged)
      ..dispose();
    _scrollController
      ..removeListener(_onScroll)
      ..dispose();
    super.dispose();
  }

  void _onSearchChanged() {
    _searchDebounce?.cancel();
    _searchDebounce = Timer(
      const Duration(milliseconds: 300),
      () => _load(reset: true),
    );
  }

  void _onScroll() {
    if (_scrollController.position.extentAfter < 300 &&
        _hasMore &&
        !_loadingMore &&
        !_loading) {
      _load(reset: false);
    }
  }

  Future<void> _load({required bool reset}) async {
    final requestId = reset ? ++_requestId : _requestId;
    final nextPage = reset ? 1 : _page + 1;
    if (reset) {
      setState(() {
        _loading = true;
        _loadingMore = false;
        _error = null;
        _page = 1;
      });
    } else {
      if (_loadingMore || _loading) return;
      setState(() => _loadingMore = true);
    }

    try {
      final result = await CommunityService(context.read<ApiService>())
          .students(search: _searchController.text.trim(), page: nextPage);
      if (!mounted || requestId != _requestId) return;
      setState(() {
        _students = reset
            ? result.students
            : [..._students, ...result.students];
        _hasMore = result.hasMore;
        _page = nextPage;
        _loading = false;
        _loadingMore = false;
        _error = null;
      });
    } catch (error) {
      if (!mounted || requestId != _requestId) return;
      setState(() {
        _loading = false;
        _loadingMore = false;
        _error = context.read<ApiService>().parseError(error).message;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Comunidade'),
        actions: [
          IconButton(
            tooltip: 'Privacidade do perfil',
            icon: const Icon(Icons.shield_outlined),
            onPressed: () => context.go('/perfil'),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 4, 20, 14),
            child: TextField(
              controller: _searchController,
              textInputAction: TextInputAction.search,
              decoration: InputDecoration(
                hintText: 'Buscar por nome ou usuário',
                prefixIcon: const Icon(Icons.search_rounded),
                suffixIcon: _searchController.text.isEmpty
                    ? null
                    : IconButton(
                        tooltip: 'Limpar busca',
                        onPressed: () => _searchController.clear(),
                        icon: const Icon(Icons.close_rounded),
                      ),
              ),
            ),
          ),
          Expanded(child: _buildBody()),
        ],
      ),
      bottomNavigationBar: const AppBottomNavigation(
        currentLocation: '/community',
      ),
    );
  }

  Widget _buildBody() {
    if (_loading && _students.isEmpty) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null && _students.isEmpty) {
      return Column(
        children: [
          Expanded(
            child: PlaceholderScreen(title: 'Comunidade', message: _error!),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
            child: OutlinedButton.icon(
              onPressed: () => _load(reset: true),
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Tentar novamente'),
            ),
          ),
        ],
      );
    }
    if (_students.isEmpty) {
      return const PlaceholderScreen(
        title: 'Comunidade',
        message: 'Nenhum perfil público encontrado.',
      );
    }

    return RefreshIndicator(
      onRefresh: () => _load(reset: true),
      child: ListView.separated(
        controller: _scrollController,
        padding: const EdgeInsets.fromLTRB(20, 0, 20, 20),
        itemCount: _students.length + (_hasMore || _loadingMore ? 1 : 0),
        separatorBuilder: (_, _) => const SizedBox(height: 10),
        itemBuilder: (context, index) {
          if (index == _students.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            );
          }
          final student = _students[index];
          return _CommunityStudentCard(
            student: student,
            onTap: () =>
                context.push<void>('/community/students/${student.id}'),
          );
        },
      ),
    );
  }
}

class CommunityStudentAvatar extends StatelessWidget {
  const CommunityStudentAvatar({
    super.key,
    required this.name,
    this.radius = 24,
  });

  final String name;
  final double radius;

  @override
  Widget build(BuildContext context) {
    final initials = name.trim().isEmpty
        ? '?'
        : name
              .trim()
              .split(RegExp(r'\s+'))
              .take(2)
              .map((part) => part.substring(0, 1).toUpperCase())
              .join();
    return CircleAvatar(
      radius: radius,
      backgroundColor: AppColors.primary.withValues(alpha: 0.13),
      child: Text(
        initials,
        style: TextStyle(
          color: AppColors.primary,
          fontWeight: FontWeight.w800,
          fontSize: radius * 0.65,
        ),
      ),
    );
  }
}

class _CommunityStudentCard extends StatelessWidget {
  const _CommunityStudentCard({required this.student, required this.onTap});

  final CommunityStudent student;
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
              CommunityStudentAvatar(name: student.name, radius: 25),
              const SizedBox(width: 13),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      student.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: AppColors.forest,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      '@${student.username}',
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        color: AppColors.textMuted,
                        fontSize: 12,
                      ),
                    ),
                    const SizedBox(height: 7),
                    if (student.statsVisible)
                      Wrap(
                        spacing: 12,
                        children: [
                          _StudentBadge(
                            icon: Icons.military_tech_outlined,
                            text: 'Nível ${student.level ?? 1}',
                          ),
                          _StudentBadge(
                            icon: Icons.stars_rounded,
                            text: '${student.score ?? 0} XP',
                          ),
                        ],
                      )
                    else
                      const _StudentBadge(
                        icon: Icons.lock_outline,
                        text: 'Estatísticas privadas',
                      ),
                  ],
                ),
              ),
              const Icon(
                Icons.chevron_right_rounded,
                color: AppColors.textMuted,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StudentBadge extends StatelessWidget {
  const _StudentBadge({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 14, color: AppColors.accentDark),
        const SizedBox(width: 4),
        Text(
          text,
          style: const TextStyle(
            color: AppColors.textMuted,
            fontSize: 11,
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    );
  }
}
