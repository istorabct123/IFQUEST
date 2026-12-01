import 'package:material_ui/material_ui.dart';
import 'package:go_router/go_router.dart';

class AppBottomNavigation extends StatelessWidget {
  const AppBottomNavigation({super.key, required this.currentLocation});

  final String currentLocation;

  int get selectedIndex {
    if (currentLocation.startsWith('/community')) return 1;
    if (currentLocation.startsWith('/disciplinas')) return 2;
    if (currentLocation.startsWith('/trilhas')) return 3;
    if (currentLocation.startsWith('/ranking')) return 4;
    if (currentLocation.startsWith('/perfil')) return 5;
    return 0;
  }

  @override
  Widget build(BuildContext context) {
    return NavigationBar(
      selectedIndex: selectedIndex,
      onDestinationSelected: (index) {
        const destinations = [
          '/home',
          '/community',
          '/disciplinas',
          '/trilhas',
          '/ranking',
          '/perfil',
        ];
        context.go(destinations[index]);
      },
      destinations: const [
        NavigationDestination(
          icon: Icon(Icons.home_outlined),
          selectedIcon: Icon(Icons.home),
          label: 'Início',
        ),
        NavigationDestination(
          icon: Icon(Icons.groups_outlined),
          selectedIcon: Icon(Icons.groups_rounded),
          label: 'Comunidade',
        ),
        NavigationDestination(
          icon: Icon(Icons.menu_book_outlined),
          selectedIcon: Icon(Icons.menu_book),
          label: 'Disciplinas',
        ),
        NavigationDestination(
          icon: Icon(Icons.map_outlined),
          selectedIcon: Icon(Icons.map),
          label: 'Aprender',
        ),
        NavigationDestination(
          icon: Icon(Icons.emoji_events_outlined),
          selectedIcon: Icon(Icons.emoji_events),
          label: 'Ranking',
        ),
        NavigationDestination(
          icon: Icon(Icons.person_outline),
          selectedIcon: Icon(Icons.person),
          label: 'Perfil',
        ),
      ],
    );
  }
}
