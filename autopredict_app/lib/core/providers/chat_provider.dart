import 'dart:async';
import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/chat_message.dart';
import '../services/api_service.dart';
import '../services/ollama_service.dart';
import 'vehicle_provider.dart';
import 'booking_provider.dart';

final _ollama = OllamaService();

class ChatNotifier extends StateNotifier<List<ChatMessage>> {
  final Ref _ref;

  ChatNotifier(this._ref) : super([]);

  final List<Map<String, String>> _history = [];

  Future<void> loadUserHistory() async {
    final prefs = await SharedPreferences.getInstance();
    final user = ApiService.activeUserName;

    final historyString = prefs.getString('chat_history_$user');
    final stateString = prefs.getString('chat_state_$user');

    if (historyString != null && stateString != null) {
      try {
        final List h = json.decode(historyString);
        _history.clear();
        for (var e in h) {
          _history.add(Map<String, String>.from(e as Map));
        }

        final List s = json.decode(stateString);
        state = s.map((e) => ChatMessage.fromJson(e)).toList();
        return;
      } catch (e) {
        print('Error parsing chat history: $e');
      }
    }

    // Initialize fresh for new user
    _history.clear();
    state = [
      ChatMessage(
        id: 'init_${DateTime.now().millisecondsSinceEpoch}',
        isAI: true,
        text: "Hi $user! I'm AutoPredict AI. How can I help with your vehicle today?",
        timestamp: DateTime.now(),
      ),
    ];
    await _saveUserHistory();
  }

  Future<void> _saveUserHistory() async {
    final prefs = await SharedPreferences.getInstance();
    final user = ApiService.activeUserName;
    await prefs.setString('chat_history_$user', json.encode(_history));
    await prefs.setString('chat_state_$user', json.encode(state.map((m) => m.toJson()).toList()));
  }

  Future<void> sendMessage(String text) async {
    if (text.trim().isEmpty) return;

    // Add user message
    final userMsg = ChatMessage(
      id: DateTime.now().millisecondsSinceEpoch.toString(),
      isAI: false,
      text: text,
      timestamp: DateTime.now(),
    );
    state = [...state, userMsg];
    _history.add({'role': 'user', 'content': text});

    // Add typing indicator
    final typingId = '${DateTime.now().millisecondsSinceEpoch}_typing';
    state = [...state, ChatMessage(
      id: typingId, isAI: true, text: '...', timestamp: DateTime.now(), isTyping: true,
    )];

    // Get current vehicle context
    final vehicle = _ref.read(vehicleProvider);
    final bookingsList = _ref.read(bookingProvider).value ?? [];
    final activeBookings = bookingsList.where((b) => b['status'] != 'CANCELLED').toList();
    final hasBooking = activeBookings.isNotEmpty;
    final bookingDesc = hasBooking ? "${activeBookings.first['service_component']} at ${activeBookings.first['slot_time']}" : "None";

    final ctx = {
      'id': ApiService.activeVehicleId,
      'speed': vehicle.speedMph,
      'rpm': vehicle.rpm,
      'coolantTemp': vehicle.coolantTempC,
      'fuel': vehicle.fuelLevelPct,
      'voltage': vehicle.batteryVoltage,
      'engineStatus': vehicle.engineStatus,
      'dtcCodes': vehicle.dtcCodes,
      'tyrePressure': vehicle.tyrePressureFl.toStringAsFixed(1),
      'activeBooking': bookingDesc,
    };

    // Stream AI response
    final aiId = '${DateTime.now().millisecondsSinceEpoch}_ai';
    String accumulated = '';

    // Replace typing indicator
    state = state.where((m) => m.id != typingId).toList();
    state = [...state, ChatMessage(
      id: aiId, isAI: true, text: '', timestamp: DateTime.now(),
    )];

    await for (final token in _ollama.chatStream(
      userMessage: text,
      vehicleContext: ctx,
      history: _history,
    )) {
      accumulated += token;
      state = [
        ...state.where((m) => m.id != aiId),
        ChatMessage(
          id: aiId, isAI: true, text: accumulated, timestamp: DateTime.now(),
        ),
      ];
    }

    // Check if AI wants to trigger an action card
    String? actionType;
    Map<String, dynamic>? actionData;

    if (accumulated.contains('ACTION:SHOW_BOOKING') && !hasBooking) {
      actionType = 'BOOKING_CARD';
      actionData = {
        'service': 'Brake Pads Service',
        'slot': 'Tomorrow · 10:00 AM',
        'technician': 'Rajesh Kumar',
        'bay': 'Bay A',
      };
    } else if (accumulated.contains('ACTION:SHOW_ALERT')) {
      actionType = 'ALERT_CARD';
      actionData = {'component': 'Brake Pads', 'urgency': 'CRITICAL'};
    }

    // Update message with action if needed
    final cleanText = accumulated
        .replaceAll('ACTION:SHOW_BOOKING', '')
        .replaceAll('ACTION:SHOW_ALERT', '')
        .trim();

    state = [
      ...state.where((m) => m.id != aiId),
      ChatMessage(
        id: aiId,
        isAI: true,
        text: cleanText,
        timestamp: DateTime.now(),
        actionType: actionType,
        actionData: actionData,
      ),
    ];

    _history.add({'role': 'assistant', 'content': cleanText});
    await _saveUserHistory();
  }

  void pushAIWarning(String component) {
    if (component.isEmpty) return;
    
    final warningText = "⚠️ CRITICAL ALERT: I have detected an imminent failure in your $component. I strongly advise you to stop driving and book a service appointment immediately. How can I assist you with this?";
    
    // Avoid sending duplicated warnings
    if (_history.isNotEmpty && _history.last['content'] == warningText) return;

    final aiId = '${DateTime.now().millisecondsSinceEpoch}_ai_warn';
    state = [
      ...state,
      ChatMessage(
        id: aiId,
        isAI: true,
        text: warningText,
        timestamp: DateTime.now(),
      ),
    ];
    _history.add({'role': 'assistant', 'content': warningText});
    _saveUserHistory();
  }

  void clearChat() {
    _history.clear();
    state = [
      ChatMessage(
        id: 'init_${DateTime.now().millisecondsSinceEpoch}',
        isAI: true,
        text: "Chat cleared. How can I help with your vehicle?",
        timestamp: DateTime.now(),
      ),
    ];
    _saveUserHistory();
  }

  void clearAction(String messageId) {
    state = state.map((m) {
      if (m.id == messageId) {
        return ChatMessage(
          id: m.id,
          isAI: m.isAI,
          text: m.text,
          timestamp: m.timestamp,
        );
      }
      return m;
    }).toList();
    _saveUserHistory();
  }

  void confirmBookingAction(String messageId, Map<String, dynamic> booking) {
    state = state.map((m) {
      if (m.id == messageId) {
        return ChatMessage(
          id: m.id,
          isAI: m.isAI,
          text: 'Great news! ✅ Your service appointment has been confirmed.',
          timestamp: m.timestamp,
          actionType: 'BOOKING_CREATED',
          actionData: {'booking': booking},
        );
      }
      return m;
    }).toList();
    _saveUserHistory();
  }
}

final chatProvider = StateNotifierProvider<ChatNotifier, List<ChatMessage>>(
  (ref) => ChatNotifier(ref),
);
