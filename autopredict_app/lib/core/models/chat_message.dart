class ChatMessage {
  final String id;
  final bool isAI;
  final String text;
  final String? actionType; // 'BOOKING_CARD' | 'ALERT_CARD' | null
  final Map<String, dynamic>? actionData;
  final DateTime timestamp;
  final bool isTyping;

  const ChatMessage({
    required this.id,
    required this.isAI,
    required this.text,
    this.actionType,
    this.actionData,
    required this.timestamp,
    this.isTyping = false,
  });

  ChatMessage copyWith({String? text, bool? isTyping, String? actionType, Map<String, dynamic>? actionData}) =>
      ChatMessage(
        id: id, isAI: isAI,
        text: text ?? this.text,
        actionType: actionType ?? this.actionType,
        actionData: actionData ?? this.actionData,
        timestamp: timestamp,
        isTyping: isTyping ?? this.isTyping,
      );

  Map<String, dynamic> toJson() => {
        'id': id,
        'isAI': isAI,
        'text': text,
        'actionType': actionType,
        'actionData': actionData,
        'timestamp': timestamp.toIso8601String(),
        'isTyping': isTyping,
      };

  factory ChatMessage.fromJson(Map<String, dynamic> json) => ChatMessage(
        id: json['id'] as String,
        isAI: json['isAI'] as bool,
        text: json['text'] as String,
        actionType: json['actionType'] as String?,
        actionData: json['actionData'] as Map<String, dynamic>?,
        timestamp: DateTime.parse(json['timestamp'] as String),
        isTyping: json['isTyping'] as bool? ?? false,
      );
}
