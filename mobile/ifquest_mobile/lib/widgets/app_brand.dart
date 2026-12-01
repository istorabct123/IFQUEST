import 'package:material_ui/material_ui.dart';
import 'package:flutter_svg/flutter_svg.dart';

class AppBrand extends StatelessWidget {
  const AppBrand({super.key, this.compact = false, this.dark = false});

  final bool compact;
  final bool dark;

  @override
  Widget build(BuildContext context) {
    return SvgPicture.asset(
      compact ? 'assets/branding/ifquest_icon.svg' : _logoAsset,
      width: compact ? 42 : 270,
      height: compact ? 42 : 72,
      fit: BoxFit.contain,
      semanticsLabel: compact
          ? 'Símbolo IFQUEST: livro, capelo e marca de conquista'
          : 'IFQUEST — Estude, aprenda, conquiste',
    );
  }

  String get _logoAsset => dark
      ? 'assets/branding/ifquest_logo_dark.svg'
      : 'assets/branding/ifquest_logo_light.svg';
}
