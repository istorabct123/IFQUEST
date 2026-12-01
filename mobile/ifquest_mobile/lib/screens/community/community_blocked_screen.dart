import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import '../../core/theme/app_colors.dart';
import '../../models/community.dart';
import '../../services/api_service.dart';
import '../../services/community_service.dart';
import 'community_screen.dart';
import '../common/placeholder_screen.dart';

class CommunityBlockedScreen extends StatefulWidget {
  const CommunityBlockedScreen({super.key});

  @override
  State<CommunityBlockedScreen> createState() => _CommunityBlockedScreenState();
}

class _CommunityBlockedScreenState extends State<CommunityBlockedScreen> {
  Future<CommunityPage>? _future;
  final Set<int> _unblocking = {};

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= CommunityService(context.read<ApiService>()).blocked();
  }

  Future<void> _unblock(CommunityStudent student) async {
    setState(() => _unblocking.add(student.id));
    try {
      await CommunityService(context.read<ApiService>()).unblock(student.id);
      if (!mounted) return;
      setState(() {
        _unblocking.remove(student.id);
        _future = CommunityService(context.read<ApiService>()).blocked();
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _unblocking.remove(student.id));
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
      appBar: AppBar(title: const Text('Perfis bloqueados')),
      body: FutureBuilder<CommunityPage>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return PlaceholderScreen(
              title: 'Perfis bloqueados',
              message: context
                  .read<ApiService>()
                  .parseError(snapshot.error!)
                  .message,
            );
          }
          final students = snapshot.data!.students;
          if (students.isEmpty) {
            return const PlaceholderScreen(
              title: 'Perfis bloqueados',
              message: 'Você ainda não bloqueou nenhum perfil.',
            );
          }
          return ListView.separated(
            padding: const EdgeInsets.all(20),
            itemCount: students.length,
            separatorBuilder: (_, _) => const SizedBox(height: 10),
            itemBuilder: (context, index) {
              final student = students[index];
              return Card(
                child: ListTile(
                  leading: CommunityStudentAvatar(name: student.name),
                  title: Text(
                    student.name,
                    style: const TextStyle(
                      color: AppColors.forest,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  subtitle: Text('@${student.username}'),
                  trailing: TextButton(
                    onPressed: _unblocking.contains(student.id)
                        ? null
                        : () => _unblock(student),
                    child: Text(
                      _unblocking.contains(student.id) ? '...' : 'Desbloquear',
                    ),
                  ),
                ),
              );
            },
          );
        },
      ),
    );
  }
}
