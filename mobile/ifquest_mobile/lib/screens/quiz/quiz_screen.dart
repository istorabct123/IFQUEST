import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';
import 'package:go_router/go_router.dart';

import '../../core/theme/app_colors.dart';
import '../../models/disciplina.dart';
import '../../models/quiz.dart';
import '../../services/api_service.dart';
import '../../services/quiz_service.dart';
import '../common/placeholder_screen.dart';

class QuizScreen extends StatefulWidget {
  const QuizScreen({super.key});

  @override
  State<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends State<QuizScreen> {
  QuizStart? _quiz;
  QuizAnswer? _feedback;
  String? _selected;
  bool _loading = true;
  String? _error;
  final Stopwatch _stopwatch = Stopwatch();

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_quiz == null && _error == null && _loading) {
      final extra = GoRouterState.of(context).extra;
      if (extra is Disciplina) {
        _start(extra.id);
      } else {
        setState(() {
          _loading = false;
          _error = 'Selecione uma disciplina para iniciar.';
        });
      }
    }
  }

  Future<void> _start(int disciplinaId) async {
    try {
      final service = QuizService(context.read<ApiService>());
      final quiz = await service.iniciar(disciplinaId);
      if (!mounted) return;
      if (quiz.finalizada) {
        setState(() {
          _quiz = quiz;
          _loading = false;
        });
        final result = await service.resultado(quiz.id);
        if (!mounted) return;
        context.push<void>('/resultado', extra: result);
        return;
      }
      setState(() {
        _quiz = quiz;
        _loading = false;
        _feedback = null;
        _selected = null;
        _stopwatch
          ..reset()
          ..start();
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = context.read<ApiService>().parseError(error).message;
        _loading = false;
      });
    }
  }

  Future<void> _answer() async {
    if (_selected == null || _quiz?.questao == null) return;
    setState(() => _loading = true);
    _stopwatch.stop();
    try {
      final feedback = await QuizService(
        context.read<ApiService>(),
      ).responder(
        sessaoId: _quiz!.id,
        questaoId: _quiz!.questao!.id,
        alternativa: _selected!,
        tempoResposta: _stopwatch.elapsedMilliseconds / 1000,
      );
      if (!mounted) return;
      setState(() {
        _feedback = feedback;
        _loading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = context.read<ApiService>().parseError(error).message;
        _loading = false;
      });
    }
  }

  Future<void> _next() async {
    if (_quiz == null) return;
    setState(() => _loading = true);
    try {
      final service = QuizService(context.read<ApiService>());
      final next = await service.consultar(_quiz!.id);
      if (!mounted) return;
      if (next.finalizada) {
        setState(() {
          _quiz = next;
          _loading = false;
        });
        final result = await service.resultado(_quiz!.id);
        if (!mounted) return;
        context.push<void>('/resultado', extra: result);
        return;
      }
      setState(() {
        _quiz = next;
        _feedback = null;
        _selected = null;
        _loading = false;
        _stopwatch
          ..reset()
          ..start();
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = context.read<ApiService>().parseError(error).message;
        _loading = false;
      });
    }
  }

  Future<void> _retry() async {
    final quiz = _quiz;
    if (quiz == null) {
      final extra = GoRouterState.of(context).extra;
      if (extra is Disciplina) {
        setState(() {
          _error = null;
          _loading = true;
        });
        await _start(extra.id);
      }
      return;
    }

    setState(() {
      _error = null;
      _loading = true;
    });
    try {
      final resumed = await QuizService(
        context.read<ApiService>(),
      ).consultar(quiz.id);
      if (!mounted) return;
      if (resumed.finalizada) {
        setState(() {
          _quiz = resumed;
          _loading = false;
        });
        final result = await QuizService(
          context.read<ApiService>(),
        ).resultado(quiz.id);
        if (!mounted) return;
        context.push<void>('/resultado', extra: result);
        return;
      }
      setState(() {
        _quiz = resumed;
        _feedback = null;
        _selected = null;
        _loading = false;
        _stopwatch
          ..reset()
          ..start();
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = context.read<ApiService>().parseError(error).message;
        _loading = false;
      });
    }
  }

  void _backToDisciplines() {
    if (context.canPop()) {
      context.pop();
    } else {
      context.go('/disciplinas');
    }
  }

  @override
  Widget build(BuildContext context) {
    final quiz = _quiz;
    final question = quiz?.questao;
    final currentQuestion = quiz == null
        ? 0
        : (quiz.respondidas + 1).clamp(
            0,
            quiz.totalQuestoes,
          );
    final progress = quiz == null || quiz.totalQuestoes == 0
        ? 0.0
        : (currentQuestion / quiz.totalQuestoes).clamp(0, 1).toDouble();

    return Scaffold(
      appBar: AppBar(
        leadingWidth: 104,
        leading: TextButton.icon(
          onPressed: _backToDisciplines,
          icon: const Icon(Icons.arrow_back_rounded, size: 19),
          label: const Text('Voltar'),
          style: TextButton.styleFrom(
            foregroundColor: AppColors.forest,
            padding: const EdgeInsets.only(left: 8),
          ),
        ),
        title: Text(quiz?.disciplinaNome ?? 'Questões'),
        actions: [
          if (quiz != null)
            Padding(
              padding: const EdgeInsets.only(right: 18),
              child: Icon(
                Icons.shuffle_rounded,
                color: AppColors.primary.withValues(alpha: 0.85),
                semanticLabel: 'Questões em ordem aleatória',
              ),
            ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? _QuizError(message: _error!, onRetry: _retry)
              : question == null || quiz == null
                  ? const PlaceholderScreen(
                      title: 'Questões',
                      message: 'Não há questões pendentes nesta sessão.',
                    )
                  : AnimatedSwitcher(
                      duration: const Duration(milliseconds: 260),
                      switchInCurve: Curves.easeOutCubic,
                      switchOutCurve: Curves.easeInCubic,
                      child: _QuestionContent(
                        key: ValueKey(question.id),
                        quiz: quiz,
                        question: question,
                        currentQuestion: currentQuestion,
                        progress: progress,
                        selected: _selected,
                        feedback: _feedback,
                        onSelect: (letter) =>
                            setState(() => _selected = letter),
                        onAnswer: _answer,
                        onNext: _next,
                      ),
                    ),
    );
  }
}

class _QuestionContent extends StatelessWidget {
  const _QuestionContent({
    super.key,
    required this.quiz,
    required this.question,
    required this.currentQuestion,
    required this.progress,
    required this.selected,
    required this.feedback,
    required this.onSelect,
    required this.onAnswer,
    required this.onNext,
  });

  final QuizStart quiz;
  final QuizQuestion question;
  final int currentQuestion;
  final double progress;
  final String? selected;
  final QuizAnswer? feedback;
  final ValueChanged<String> onSelect;
  final VoidCallback onAnswer;
  final VoidCallback onNext;

  @override
  Widget build(BuildContext context) {
    return ListView(
      key: ValueKey('question-${question.id}'),
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'QUESTÃO ${currentQuestion.toString().padLeft(2, '0')}',
              style: const TextStyle(
                color: AppColors.primary,
                fontSize: 12,
                letterSpacing: 1.1,
                fontWeight: FontWeight.w800,
              ),
            ),
            Text(
              '$currentQuestion / ${quiz.totalQuestoes}',
              style: const TextStyle(
                color: AppColors.textMuted,
                fontWeight: FontWeight.w700,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        ClipRRect(
          borderRadius: BorderRadius.circular(10),
          child: LinearProgressIndicator(
            value: progress,
            minHeight: 8,
            color: AppColors.primary,
            backgroundColor: AppColors.primary.withValues(alpha: 0.12),
          ),
        ),
        const SizedBox(height: 22),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    const Icon(
                      Icons.auto_stories_outlined,
                      color: AppColors.primary,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        quiz.disciplinaNome,
                        style: const TextStyle(
                          color: AppColors.primaryDark,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                    const Icon(
                      Icons.shuffle_rounded,
                      color: AppColors.textMuted,
                      size: 18,
                    ),
                  ],
                ),
                const SizedBox(height: 18),
                SelectableText(
                  question.enunciado,
                  style: Theme.of(context).textTheme.titleLarge?.copyWith(
                        height: 1.45,
                        fontSize: 19,
                      ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        ...question.alternativas.map(
          (alternative) => Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: _AnswerOption(
              alternative: alternative,
              selected: selected == alternative.letra,
              feedback: feedback,
              onTap: feedback == null
                  ? () => onSelect(alternative.letra)
                  : null,
            ),
          ),
        ),
        if (feedback != null) ...[
          const SizedBox(height: 6),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: feedback!.correta
                  ? AppColors.primary.withValues(alpha: 0.09)
                  : AppColors.errorBackground,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Row(
              children: [
                Icon(
                  feedback!.correta
                      ? Icons.check_circle_rounded
                      : Icons.info_outline_rounded,
                  color: feedback!.correta
                      ? AppColors.primary
                      : AppColors.error,
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: Text(
                    feedback!.correta
                        ? 'Resposta correta! Muito bem.'
                        : 'Resposta incorreta. A alternativa correta é '
                            '${feedback!.alternativaCorreta.toUpperCase()}.',
                    style: TextStyle(
                      color: feedback!.correta
                          ? AppColors.primaryDark
                          : AppColors.error,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          ElevatedButton.icon(
            onPressed: onNext,
            icon: const Icon(Icons.arrow_forward_rounded),
            label: const Text('Próxima questão'),
          ),
        ] else
          ElevatedButton.icon(
            onPressed: selected == null ? null : onAnswer,
            icon: const Icon(Icons.check_rounded),
            label: const Text('Confirmar resposta'),
          ),
      ],
    );
  }
}

class _AnswerOption extends StatelessWidget {
  const _AnswerOption({
    required this.alternative,
    required this.selected,
    required this.feedback,
    required this.onTap,
  });

  final QuizAlternative alternative;
  final bool selected;
  final QuizAnswer? feedback;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final isCorrect =
        feedback != null && feedback!.alternativaCorreta == alternative.letra;
    final isIncorrectSelection = feedback != null && selected && !isCorrect;
    final color = isCorrect
        ? AppColors.primary
        : isIncorrectSelection
            ? AppColors.error
            : selected
                ? AppColors.primary
                : AppColors.border;
    final background = isCorrect
        ? AppColors.primary.withValues(alpha: 0.1)
        : isIncorrectSelection
            ? AppColors.errorBackground
            : selected
                ? AppColors.primary.withValues(alpha: 0.07)
                : AppColors.surface;

    return AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: color,
          width: selected || isCorrect ? 1.6 : 1,
        ),
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(16),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 15),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  width: 30,
                  height: 30,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: selected || isCorrect
                        ? color
                        : color.withValues(alpha: 0.12),
                    shape: BoxShape.circle,
                  ),
                  child: isCorrect
                      ? const Icon(Icons.check, color: Colors.white, size: 18)
                      : Text(
                          alternative.letra.toUpperCase(),
                          style: TextStyle(
                            color: selected || isIncorrectSelection
                                ? Colors.white
                                : AppColors.textMuted,
                            fontWeight: FontWeight.w800,
                          ),
                        ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.only(top: 4),
                    child: SelectableText(
                      alternative.texto,
                      style: const TextStyle(
                        color: AppColors.text,
                        height: 1.35,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _QuizError extends StatelessWidget {
  const _QuizError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(
              Icons.cloud_off_outlined,
              color: AppColors.textMuted,
              size: 44,
            ),
            const SizedBox(height: 12),
            Text(
              message,
              textAlign: TextAlign.center,
              style: const TextStyle(color: AppColors.textMuted),
            ),
            const SizedBox(height: 18),
            OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Tentar novamente'),
            ),
          ],
        ),
      ),
    );
  }
}
