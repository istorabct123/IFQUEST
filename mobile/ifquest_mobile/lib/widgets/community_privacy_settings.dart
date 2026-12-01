import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../core/theme/app_colors.dart';
import '../services/api_service.dart';
import '../services/community_service.dart';

class CommunityPrivacySettings extends StatefulWidget {
  const CommunityPrivacySettings({super.key});

  @override
  State<CommunityPrivacySettings> createState() =>
      _CommunityPrivacySettingsState();
}

class _CommunityPrivacySettingsState extends State<CommunityPrivacySettings> {
  Future<Map<String, dynamic>>? _future;
  bool _saving = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= CommunityService(context.read<ApiService>()).privacy();
  }

  Future<void> _update(String key, dynamic value) async {
    setState(() => _saving = true);
    try {
      final result = await CommunityService(context.read<ApiService>())
          .updatePrivacy({key: value});
      if (!mounted) return;
      setState(() {
        _future = Future.value(result);
        _saving = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() => _saving = false);
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(context.read<ApiService>().parseError(error).message),
        ),
      );
    }
  }

  Future<void> _editPublicName(String currentName) async {
    final controller = TextEditingController(text: currentName);
    final name = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Nome público'),
        content: TextField(
          controller: controller,
          maxLength: 80,
          autofocus: true,
          decoration: const InputDecoration(
            labelText: 'Como a comunidade verá você',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, controller.text),
            child: const Text('Salvar'),
          ),
        ],
      ),
    );
    controller.dispose();
    if (name == null || !mounted) return;
    await _update('nome_publico', name.trim());
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<Map<String, dynamic>>(
      future: _future,
      builder: (context, snapshot) {
        if (snapshot.connectionState == ConnectionState.waiting) {
          return const Card(
            child: Padding(
              padding: EdgeInsets.all(20),
              child: Center(child: CircularProgressIndicator()),
            ),
          );
        }
        if (snapshot.hasError) {
          return Card(
            child: ListTile(
              leading: const Icon(Icons.shield_outlined),
              title: const Text('Privacidade da comunidade'),
              subtitle: Text(
                context.read<ApiService>().parseError(snapshot.error!).message,
              ),
              trailing: IconButton(
                tooltip: 'Tentar novamente',
                onPressed: () => setState(() {
                  _future = CommunityService(context.read<ApiService>())
                      .privacy();
                }),
                icon: const Icon(Icons.refresh_rounded),
              ),
            ),
          );
        }

        final preferences = snapshot.data!;
        return Card(
          child: Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: Icon(
                    Icons.shield_outlined,
                    color: AppColors.primary,
                  ),
                  title: Text(
                    'Privacidade da comunidade',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  subtitle: Text(
                    'Matrícula, e-mail, telefone e curso nunca são públicos.',
                  ),
                ),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Nome público'),
                  subtitle: Text(
                    (preferences['nome_publico'] as String? ?? '').isEmpty
                        ? 'Seu nome de usuário será exibido'
                        : preferences['nome_publico'] as String,
                  ),
                  trailing: const Icon(Icons.edit_outlined),
                  onTap: _saving
                      ? null
                      : () => _editPublicName(
                          preferences['nome_publico'] as String? ?? '',
                        ),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Perfil visível na comunidade'),
                  subtitle: const Text(
                    'Permite encontrar e abrir seu perfil público.',
                  ),
                  value: preferences['perfil_publico'] as bool? ?? false,
                  onChanged: _saving
                      ? null
                      : (value) => _update('perfil_publico', value),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Compartilhar estatísticas'),
                  subtitle: const Text(
                    'Pontos, nível e estatísticas de aprendizagem.',
                  ),
                  value: preferences['estatisticas_publicas'] as bool? ?? false,
                  onChanged: _saving
                      ? null
                      : (value) => _update('estatisticas_publicas', value),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Compartilhar conquistas'),
                  subtitle: const Text(
                    'Exibe suas conquistas desbloqueadas no perfil.',
                  ),
                  value: preferences['conquistas_publicas'] as bool? ?? false,
                  onChanged: _saving
                      ? null
                      : (value) => _update('conquistas_publicas', value),
                ),
                Align(
                  alignment: Alignment.centerLeft,
                  child: TextButton.icon(
                    onPressed: _saving
                        ? null
                        : () => context.push<void>('/community/blocked'),
                    icon: const Icon(Icons.block_outlined),
                    label: const Text('Perfis bloqueados'),
                  ),
                ),
                if (_saving) const LinearProgressIndicator(),
              ],
            ),
          ),
        );
      },
    );
  }
}
