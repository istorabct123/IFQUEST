import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

import 'package:ifquest_mobile/main.dart';
import 'package:ifquest_mobile/providers/auth_provider.dart';
import 'package:ifquest_mobile/services/api_service.dart';
import 'package:ifquest_mobile/screens/login/login_screen.dart';

Widget testApp() {
  return MultiProvider(
    providers: [
      Provider<ApiService>(create: (_) => ApiService()),
      ChangeNotifierProxyProvider<ApiService, AuthProvider>(
        create: (context) =>
            AuthProvider(apiService: context.read<ApiService>()),
        update: (_, api, previous) =>
            previous ?? AuthProvider(apiService: api),
      ),
    ],
    child: const IFQuestApp(),
  );
}

void main() {
  testWidgets('IFQUEST starts on the splash route', (tester) async {
    await tester.pumpWidget(testApp());
    await tester.pump();

    expect(find.text('IFQUEST'), findsWidgets);
  });

  testWidgets('Login screen renders required fields', (tester) async {
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiService>(create: (_) => ApiService()),
          ChangeNotifierProxyProvider<ApiService, AuthProvider>(
            create: (context) =>
                AuthProvider(apiService: context.read<ApiService>()),
            update: (_, api, previous) =>
                previous ?? AuthProvider(apiService: api),
          ),
        ],
        child: const MaterialApp(home: LoginScreen()),
      ),
    );
    await tester.pump();

    expect(find.text('Entrar'), findsWidgets);
  });
}
