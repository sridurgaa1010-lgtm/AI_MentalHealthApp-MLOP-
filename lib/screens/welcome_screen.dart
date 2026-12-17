
import 'package:flutter/material.dart';
import 'home_screen.dart';

class WelcomeScreen extends StatelessWidget {
  final String language;

  const WelcomeScreen({super.key, required this.language});

  static const Color plum = Color(0xFF684477);
  static const Color cream = Color(0xFFFFFAF5);
  static const Color lavender = Color(0xFFEDE3F5);

  static const Map<String, Map<String, String>> translations = {
    'English': {
      'welcome': 'Welcome to Supportify',
      'description':
          'A safe space to understand your feelings, find your focus, and take care of yourself.',
      'selected': 'YOUR SELECTED LANGUAGE',
      'continue': 'Continue',
      'footer': 'Take one step at a time 💜',
    },
    'Malayalam': {
      'welcome': 'Supportify-ലേക്ക് സ്വാഗതം',
      'description':
          'നിങ്ങളുടെ വികാരങ്ങൾ മനസ്സിലാക്കാനും ശ്രദ്ധ കേന്ദ്രീകരിക്കാനും സ്വയം പരിപാലിക്കാനുമുള്ള സുരക്ഷിതമായ ഇടം.',
      'selected': 'നിങ്ങൾ തിരഞ്ഞെടുത്ത ഭാഷ',
      'continue': 'തുടരുക',
      'footer': 'ഓരോ ചുവടും പതുക്കെ മുന്നോട്ട് 💜',
    },
    'Kannada': {
      'welcome': 'Supportify ಗೆ ಸ್ವಾಗತ',
      'description':
          'ನಿಮ್ಮ ಭಾವನೆಗಳನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು, ಗಮನ ಕೇಂದ್ರೀಕರಿಸಲು ಮತ್ತು ನಿಮ್ಮನ್ನು ನೋಡಿಕೊಳ್ಳಲು ಸುರಕ್ಷಿತ ಸ್ಥಳ.',
      'selected': 'ನೀವು ಆಯ್ಕೆ ಮಾಡಿದ ಭಾಷೆ',
      'continue': 'ಮುಂದುವರಿಸಿ',
      'footer': 'ಒಂದೊಂದು ಹೆಜ್ಜೆಯಾಗಿ ಮುಂದೆ ಸಾಗಿ 💜',
    },
    'Hindi': {
      'welcome': 'Supportify में आपका स्वागत है',
      'description':
          'अपनी भावनाओं को समझने, ध्यान केंद्रित करने और अपना ख्याल रखने के लिए एक सुरक्षित जगह।',
      'selected': 'आपकी चुनी हुई भाषा',
      'continue': 'जारी रखें',
      'footer': 'एक-एक कदम आगे बढ़ें 💜',
    },
    'Tamil': {
      'welcome': 'Supportify-க்கு வரவேற்கிறோம்',
      'description':
          'உங்கள் உணர்வுகளைப் புரிந்துகொள்ளவும், கவனம் செலுத்தவும், உங்களைப் பார்த்துக்கொள்ளவும் பாதுகாப்பான இடம்.',
      'selected': 'நீங்கள் தேர்ந்தெடுத்த மொழி',
      'continue': 'தொடரவும்',
      'footer': 'ஒவ்வொரு அடியாக முன்னேறுங்கள் 💜',
    },
    'Telugu': {
      'welcome': 'Supportify కు స్వాగతం',
      'description':
          'మీ భావాలను అర్థం చేసుకోవడానికి, ఏకాగ్రత సాధించడానికి మరియు మిమ్మల్ని మీరు చూసుకోవడానికి ఒక సురక్షితమైన స్థలం.',
      'selected': 'మీరు ఎంచుకున్న భాష',
      'continue': 'కొనసాగించండి',
      'footer': 'ఒక్కో అడుగు ముందుకు వేయండి 💜',
    },
  };

  @override
  Widget build(BuildContext context) {
    final text = translations[language] ?? translations['English']!;

    return Scaffold(
      backgroundColor: cream,
      body: Container(
        width: double.infinity,
        decoration: const BoxDecoration(
          gradient: LinearGradient(
            colors: [cream, lavender, cream],
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
          ),
        ),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(
                horizontal: 28,
                vertical: 30,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Container(
                    height: 115,
                    width: 115,
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(35),
                    ),
                    child: const Icon(
                      Icons.favorite_rounded,
                      size: 65,
                      color: plum,
                    ),
                  ),
                  const SizedBox(height: 32),
                  Text(
                    text!['welcome']!,
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 29,
                      fontWeight: FontWeight.bold,
                      color: plum,
                    ),
                  ),
                  const SizedBox(height: 14),
                  Text(
                    text['description']!,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 15,
                      height: 1.6,
                      color: plum.withValues(alpha: 0.8),
                    ),
                  ),
                  const SizedBox(height: 32),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 22,
                      vertical: 16,
                    ),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(18),
                    ),
                    child: Column(
                      children: [
                        Text(
                          text['selected']!,
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            letterSpacing: 1,
                            color: plum.withValues(alpha: 0.65),
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          language,
                          textAlign: TextAlign.center,
                          style: const TextStyle(
                            fontSize: 19,
                            fontWeight: FontWeight.bold,
                            color: plum,
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 40),
                  SizedBox(
                    width: 220,
                    height: 52,
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        backgroundColor: plum,
                        foregroundColor: Colors.white,
                        elevation: 2,
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(18),
                        ),
                      ),
                      onPressed: () {
                        Navigator.push(
                          context,
                          MaterialPageRoute(
                            builder: (context) =>
                                HomeScreen(language: language),
                          ),
                        );
                      },
                      child: Text(
                        text['continue']!,
                        style: const TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(height: 28),
                  Text(
                    text['footer']!,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 13,
                      color: plum.withValues(alpha: 0.7),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
