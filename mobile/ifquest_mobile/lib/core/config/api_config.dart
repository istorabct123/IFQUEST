class ApiConfig {
  const ApiConfig._();

  static const String baseUrl = String.fromEnvironment(
    'IFQUEST_API_BASE_URL',
    defaultValue: 'https://ifquest.onrender.com/api/v1/',
  );
}
