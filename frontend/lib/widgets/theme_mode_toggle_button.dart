import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/app_settings_provider.dart';
import '../theme/app_colors.dart';

/// Top-right action button toggling between Dark Mode and Bright (Light) Mode.
class ThemeModeToggleButton extends StatelessWidget {
  const ThemeModeToggleButton({super.key});

  @override
  Widget build(BuildContext context) {
    final settings = context.watch<AppSettingsProvider>();
    final isDark = Theme.of(context).brightness == Brightness.dark;
    final tooltip = isDark ? 'Switch to Bright Mode' : 'Switch to Dark Mode';

    return IconButton(
      tooltip: tooltip,
      onPressed: () => settings.toggleThemeMode(currentlyDark: isDark),
      icon: AnimatedSwitcher(
        duration: const Duration(milliseconds: 200),
        child: Icon(
          isDark ? Icons.light_mode_rounded : Icons.dark_mode_rounded,
          key: ValueKey<bool>(isDark),
          color: isDark ? AppColors.accentAmber : AppColors.primary,
        ),
      ),
    );
  }
}
