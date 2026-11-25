import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

final webSocketProvider = StreamProvider<Map<String, dynamic>>((ref) async* {
  final wsUri = Uri.parse('wss://discrepant-ungorged-adelaide.ngrok-free.dev/ws/dashboard');
  
  while (true) {
    WebSocketChannel? channel;
    try {
      channel = WebSocketChannel.connect(wsUri);
      
      ref.onDispose(() {
        channel?.sink.close();
      });

      await for (final message in channel.stream) {
        if (message is String) {
          try {
            final data = jsonDecode(message) as Map<String, dynamic>;
            yield data;
          } catch (_) {
            print("WS Decode error: $_");
          }
        }
      }
    } catch (e) {
      print("WebSocket disconnected: $e");
    }
    
    // Auto-reconnect delay
    await Future.delayed(const Duration(seconds: 3));
  }
});

// A global provider to track if a critical alert has fired, so we can reveal the dashboard banner dynamically.
final activeAlertProvider = StateProvider<bool>((ref) => false);
final alertComponentProvider = StateProvider<String?>((ref) => null);
