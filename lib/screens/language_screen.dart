
import 'package:flutter/material.dart';
import 'welcome_screen.dart';

class LanguageScreen extends StatelessWidget {
  const LanguageScreen({super.key});

  static const Color plum = Color(0xFF684477);
  static const Color cream = Color(0xFFFFFAF5);
  static const Color lavender = Color(0xFFEDE3F5);

  // Internal names used by the app.
  static const List<String> languages = [
    'English',
    'Malayalam',
    'Kannada',
    'Hindi',
    'Tamil',
    'Telugu',
  ];

  // Names displayed to the user.
  static const List<String> displayLanguages = [
    'English',
    '\u{0D2E}\u{0D32}\u{0D2F}\u{0D3E}\u{0D33}\u{0D02}',
    '\u{0C95}\u{0CA8}\u{0CCD}\u{0CA8}\u{0C95}\u{0CA1}',
    '\u{0939}\u{093F}\u{0902}\u{0926}\u{0940}',
    '\u{0BA4}\u{0BAE}\u{0BBF}\u{0BB4}',
    '\u{0C24}\u{0C46}\u{0C32}\u{0C41}\u{0C17}\u{0C41}',
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: cream,
      appBar: AppBar(
        title: const Text(
          'Choose Language',
          style: TextStyle(
            color: plum,
            fontWeight: FontWeight.bold,
          ),
        ),
        centerTitle: true,
        backgroundColor: cream,
        foregroundColor: plum,
        elevation: 0,
      ),
      body: Container(
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            colors: [cream, lavender, cream],
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
          ),
        ),
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.all(22),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Select your preferred language',
                  style: TextStyle(
                    fontSize: 23,
                    fontWeight: FontWeight.bold,
                    color: plum,
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  'Choose the language you feel most comfortable with.',
                  style: TextStyle(
                    fontSize: 14,
                    color: plum.withValues(alpha: 0.75),
                  ),
                ),
                const SizedBox(height: 25),
                Expanded(
                  child: ListView.builder(
                    itemCount: languages.length,
                    itemBuilder: (context, index) {
                      return Card(
                        color: Colors.white,
                        elevation: 1,
                        margin: const EdgeInsets.only(bottom: 13),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(18),
                        ),
                        child: ListTile(
                          contentPadding: const EdgeInsets.symmetric(
                            horizontal: 20,
                            vertical: 9,
                          ),
                          title: Text(
                            displayLanguages[index],
                            style: const TextStyle(
                              fontSize: 19,
                              fontWeight: FontWeight.w600,
                              color: plum,
                            ),
                          ),
                          trailing: const Icon(
                            Icons.arrow_forward_ios_rounded,
                            color: plum,
                            size: 19,
                          ),
                          onTap: () {
                            Navigator.push(
                              context,
                              MaterialPageRoute(
                                builder: (context) => WelcomeScreen(
                                  language: languages[index],
                                ),
                              ),
                            );
                          },
                        ),
                      );
                    },
                  ),
                ),
                const SizedBox(height: 10),
                Center(
                  child: Text(
                    'Your comfort, your language \u{1F49C}',
                    style: TextStyle(
                      fontSize: 13,
                      color: plum.withValues(alpha: 0.7),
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
