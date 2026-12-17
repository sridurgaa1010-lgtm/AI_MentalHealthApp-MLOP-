
import 'dart:convert';
import 'package:http/http.dart' as http;

class AiChatService {
  static const String baseUrl = 'http://10.0.2.2:8001';

  Future<Map<String, dynamic>> sendMessage(
    String message,
    List<Map<String, String>> conversationHistory,
    String language,
  ) async {
    final url = Uri.parse('$baseUrl/chat');

    try {
      print('MINDMATE: Sending request to $url');
      print('MINDMATE: Message: $message');
      print('MINDMATE: Language: $language');

      final response = await http
          .post(
            url,
            headers: {
              'Content-Type': 'application/json',
              'Accept': 'application/json',
            },
            body: jsonEncode({
              'message': message,
              'language': language,
              'conversation_history': conversationHistory,
            }),
          )
          .timeout(const Duration(seconds: 90));

      print('MINDMATE: Status code: ${response.statusCode}');
      print('MINDMATE: Response: ${response.body}');

      if (response.statusCode == 200) {
        return jsonDecode(response.body) as Map<String, dynamic>;
      }

      throw Exception(
        'Server error ${response.statusCode}: ${response.body}',
      );
    } catch (e) {
      print('MINDMATE API ERROR: $e');
      rethrow;
    }
  }
}
