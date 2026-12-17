
import 'package:flutter/material.dart';
import '../services/mood_service.dart';
import '../services/app_translations.dart';
import 'mood_history_screen.dart';
import 'journal_screen.dart';
import 'exam_calm_screen.dart';
import 'focus_zone_screen.dart';
import 'mindmate_screen.dart';

class HomeScreen extends StatefulWidget {
  final String language;

  const HomeScreen({super.key, required this.language});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final MoodService moodService = MoodService();

  int selectedIndex = 0;
  int historyVersion = 0;
  String? selectedMood;

  static const Color plum = Color(0xFF684477);
  static const Color cream = Color(0xFFFFFAF5);
  static const Color lavender = Color(0xFFEDE3F5);
  static const Color mint = Color(0xFFE1F2E9);

  String t(String key) => AppTranslations.get(widget.language, key);

  String getGreeting() {
    final hour = DateTime.now().hour;

    if (hour < 12) return t('morning');
    if (hour < 17) return t('afternoon');
    return t('evening');
  }

  String getMoodLabel(String mood) {
    final key = {
      'Happy': 'happy',
      'Calm': 'calm',
      'Okay': 'okay',
      'Sad': 'sad',
      'Anxious': 'anxious',
    }[mood];

    return key == null ? mood : t(key);
  }

  Future<void> saveMood(String mood) async {
    await moodService.saveMood(mood);

    if (!mounted) return;

    setState(() {
      selectedMood = mood;
      historyVersion++;
    });

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('${getMoodLabel(mood)} ${t('saved')} 🌿'),
        backgroundColor: plum,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  void openJournal() {
    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const JournalScreen()),
    );
  }

  void openExamCalm() {
    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const ExamCalmScreen()),
    );
  }

  void openFocusZone() {
    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => const FocusZoneScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: cream,
      body: SafeArea(
        child: IndexedStack(
          index: selectedIndex,
          children: [
            buildHomePage(),
            MindMateScreen(language: widget.language),
            MoodHistoryScreen(
              key: ValueKey(historyVersion),
              showAppBar: false,
            ),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: selectedIndex,
        onDestinationSelected: (index) {
          setState(() => selectedIndex = index);
        },
        backgroundColor: Colors.white,
        indicatorColor: lavender,
        elevation: 4,
        destinations: [
          NavigationDestination(
            icon: const Icon(Icons.home_outlined),
            selectedIcon: const Icon(Icons.home_rounded),
            label: t('home'),
          ),
          NavigationDestination(
            icon: const Icon(Icons.chat_bubble_outline_rounded),
            selectedIcon: const Icon(Icons.chat_rounded),
            label: t('mindmate'),
          ),
          NavigationDestination(
            icon: const Icon(Icons.insights_outlined),
            selectedIcon: const Icon(Icons.insights_rounded),
            label: t('progress'),
          ),
        ],
      ),
    );
  }

  Widget buildHomePage() {
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(20, 18, 20, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header
          Row(
            children: [
              Container(
                height: 46,
                width: 46,
                decoration: BoxDecoration(
                  color: lavender,
                  borderRadius: BorderRadius.circular(15),
                ),
                child: const Icon(
                  Icons.spa_rounded,
                  color: plum,
                  size: 27,
                ),
              ),
              const SizedBox(width: 11),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text(
                      'Supportify',
                      style: TextStyle(
                        fontSize: 21,
                        fontWeight: FontWeight.bold,
                        color: plum,
                      ),
                    ),
                    Text(
                      t('tagline'),
                      softWrap: true,
                      style: const TextStyle(
                        fontSize: 11,
                        color: Colors.grey,
                      ),
                    ),
                  ],
                ),
              ),
              const CircleAvatar(
                backgroundColor: mint,
                child: Icon(
                  Icons.person_outline_rounded,
                  color: plum,
                ),
              ),
            ],
          ),

          const SizedBox(height: 30),

          Text(
            '${getGreeting()} 🌿',
            style: const TextStyle(
              fontSize: 27,
              fontWeight: FontWeight.bold,
              color: plum,
            ),
          ),

          const SizedBox(height: 7),

          Text(
            t('breathe'),
            softWrap: true,
            style: TextStyle(
              color: Colors.grey.shade700,
              fontSize: 14,
              height: 1.5,
            ),
          ),

          const SizedBox(height: 25),

          // Mood check-in
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(19),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [
                  Color(0xFFF0E7F7),
                  Color(0xFFE5F1E9),
                ],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(24),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '${t('checkin')} 💜',
                  softWrap: true,
                  style: const TextStyle(
                    color: plum,
                    fontSize: 19,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 7),
                Text(
                  t('feeling'),
                  softWrap: true,
                  style: const TextStyle(
                    color: Color(0xFF665B6C),
                    fontSize: 14,
                  ),
                ),
                const SizedBox(height: 20),

                // Flexible mood options
                Row(
                  children: [
                    Expanded(child: moodOption('😊', 'Happy')),
                    Expanded(child: moodOption('😌', 'Calm')),
                    Expanded(child: moodOption('🙂', 'Okay')),
                    Expanded(child: moodOption('😔', 'Sad')),
                    Expanded(child: moodOption('😟', 'Anxious')),
                  ],
                ),

                if (selectedMood != null) ...[
                  const SizedBox(height: 15),
                  Text(
                    '${t('feeling_today')} '
                    '${getMoodLabel(selectedMood!)}. '
                    '${t('thankyou')}',
                    softWrap: true,
                    style: const TextStyle(
                      color: plum,
                      fontWeight: FontWeight.w500,
                      fontSize: 12,
                    ),
                  ),
                ],
              ],
            ),
          ),

          const SizedBox(height: 27),

          // Daily reminder
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: plum,
              borderRadius: BorderRadius.circular(21),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        t('reminder'),
                        softWrap: true,
                        style: const TextStyle(
                          color: Color(0xFFE8D8F1),
                          fontSize: 12,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        t('reminder_text'),
                        softWrap: true,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 17,
                          fontWeight: FontWeight.w600,
                          height: 1.4,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 10),
                const Icon(
                  Icons.favorite_rounded,
                  color: Color(0xFFE8C9EE),
                  size: 35,
                ),
              ],
            ),
          ),

          const SizedBox(height: 28),

          Text(
            t('wellbeing'),
            softWrap: true,
            style: const TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.bold,
              color: plum,
            ),
          ),

          const SizedBox(height: 5),

          Text(
            t('small_steps'),
            softWrap: true,
            style: TextStyle(
              color: Colors.grey.shade600,
              fontSize: 13,
            ),
          ),

          const SizedBox(height: 17),

          // Feature cards - first row
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: featureCard(
                  icon: Icons.menu_book_rounded,
                  title: t('journal'),
                  subtitle: t('journal_sub'),
                  color: lavender,
                  onTap: openJournal,
                ),
              ),
              const SizedBox(width: 13),
              Expanded(
                child: featureCard(
                  icon: Icons.school_rounded,
                  title: t('exam'),
                  subtitle: t('exam_sub'),
                  color: const Color(0xFFFFEBD9),
                  onTap: openExamCalm,
                ),
              ),
            ],
          ),

          const SizedBox(height: 13),

          // Feature cards - second row
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: featureCard(
                  icon: Icons.chat_rounded,
                  title: t('mindmate_ai'),
                  subtitle: t('mindmate_sub'),
                  color: mint,
                  onTap: () {
                    setState(() => selectedIndex = 1);
                  },
                ),
              ),
              const SizedBox(width: 13),
              Expanded(
                child: featureCard(
                  icon: Icons.show_chart_rounded,
                  title: t('history'),
                  subtitle: t('history_sub'),
                  color: const Color(0xFFE4ECF8),
                  onTap: () {
                    setState(() => selectedIndex = 2);
                  },
                ),
              ),
            ],
          ),

          const SizedBox(height: 13),

          // Focus zone
          InkWell(
            onTap: openFocusZone,
            borderRadius: BorderRadius.circular(20),
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.all(17),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: const Color(0xFFF0EAF2),
                ),
              ),
              child: Row(
                children: [
                  Container(
                    height: 48,
                    width: 48,
                    decoration: BoxDecoration(
                      color: lavender,
                      borderRadius: BorderRadius.circular(14),
                    ),
                    child: const Icon(
                      Icons.timer_rounded,
                      color: plum,
                      size: 26,
                    ),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          t('focus'),
                          softWrap: true,
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                            color: plum,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          t('focus_sub'),
                          softWrap: true,
                          style: const TextStyle(
                            fontSize: 12,
                            color: Colors.grey,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const Icon(
                    Icons.arrow_forward_ios_rounded,
                    color: plum,
                    size: 17,
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 20),

          Center(
            child: Text(
              '${t('footer')} 💜',
              textAlign: TextAlign.center,
              softWrap: true,
              style: TextStyle(
                color: Colors.grey.shade500,
                fontSize: 12,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget moodOption(String emoji, String mood) {
    final isSelected = selectedMood == mood;

    return GestureDetector(
      onTap: () => saveMood(mood),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          AnimatedContainer(
            duration: const Duration(milliseconds: 180),
            height: 42,
            width: 42,
            decoration: BoxDecoration(
              color: isSelected ? plum : Colors.white,
              borderRadius: BorderRadius.circular(15),
              border: Border.all(
                color: isSelected ? plum : Colors.white,
                width: 2,
              ),
            ),
            alignment: Alignment.center,
            child: Text(
              emoji,
              style: const TextStyle(fontSize: 22),
            ),
          ),
          const SizedBox(height: 7),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 2),
            child: Text(
              getMoodLabel(mood),
              textAlign: TextAlign.center,
              softWrap: true,
              maxLines: 2,
              style: TextStyle(
                fontSize: 9,
                height: 1.2,
                fontWeight:
                    isSelected ? FontWeight.bold : FontWeight.normal,
                color: isSelected ? plum : Colors.black87,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget featureCard({
    required IconData icon,
    required String title,
    required String subtitle,
    required Color color,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(20),
      child: Container(
        constraints: const BoxConstraints(minHeight: 145),
        padding: const EdgeInsets.all(15),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: const Color(0xFFF0EAF2),
          ),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Container(
              height: 42,
              width: 42,
              decoration: BoxDecoration(
                color: color,
                borderRadius: BorderRadius.circular(13),
              ),
              child: Icon(
                icon,
                color: plum,
                size: 23,
              ),
            ),
            const SizedBox(height: 14),
            Text(
              title,
              softWrap: true,
              style: const TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.bold,
                color: plum,
                height: 1.3,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              subtitle,
              softWrap: true,
              style: TextStyle(
                fontSize: 11,
                height: 1.4,
                color: Colors.grey.shade600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
