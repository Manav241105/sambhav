import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../core/providers/chat_provider.dart';
import '../../core/theme/app_theme.dart';
import '../../core/theme/colors.dart';
import '../../core/theme/typography.dart';
import '../../core/services/api_service.dart';

class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});
  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _phone = TextEditingController();
  final _otp   = TextEditingController();
  bool _otpSent = false;
  bool _loading = false;

  // Phone → vehicle_id mapping (source of truth is the server).
  // This static map is only used as a fallback if the API is unreachable.
  static const _phoneMap = {
    '9819579171': 'VIN123XYZ',  // Hitansh
    '9145671250': 'V-990-AB',   // Manav
    '7718095569': 'EV-100-XYZ', // Akshat
  };

  Future<void> _sendOtp() async {
    setState(() => _loading = true);
    await Future.delayed(const Duration(seconds: 1));
    setState(() { _otpSent = true; _loading = false; });
  }

  Future<void> _verify() async {
    setState(() => _loading = true);

    final phone = _phone.text.trim();
    final targetVehicleId = _phoneMap[phone] ?? 'VIN123XYZ';

    // Fetch the full vehicle+user profile list from backend
    final vehicles = await ApiService().getVehicleList();
    final profile = vehicles.firstWhere(
      (v) => v['vehicle_id'] == targetVehicleId,
      orElse: () => vehicles.isNotEmpty ? vehicles.first : {
        'vehicle_id': 'VIN123XYZ',
        'make': 'Mahindra', 'model': 'Scorpio N Z8', 'year': 2023,
        'vin': 'MH01CT3808', 'number_plate': 'MH 01 CT 3808',
        'customer_username': 'Guest', 'customer_email': 'guest@autopredict.ai',
      },
    );

    // Populate all static fields from the DB profile
    ApiService.activeVehicleId   = profile['vehicle_id']        ?? 'VIN123XYZ';
    ApiService.activeUserName    = profile['customer_username']  ?? 'Guest';
    ApiService.activeUserEmail   = profile['customer_email']     ?? '';
    ApiService.activeNumberPlate = profile['number_plate']       ?? '';
    final make  = profile['make']  ?? 'Mahindra';
    final model = profile['model'] ?? 'Scorpio N Z8';
    final plate = profile['number_plate'] ?? '';
    ApiService.activeVehicleDesc = '$make $model ($plate)';

    if (mounted) {
      ref.read(chatProvider.notifier).loadUserHistory();
      // Auto-trigger simulation with a random component (no component argument
      // means the server picks at random from battery/brake_pads/coolant/engine)
      ApiService().simulateDegradation(component: '');
      context.go('/home');
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    return Scaffold(
      backgroundColor: colors.scaffoldBg,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 40),
              Text('Welcome Back', style: kTitle(color: colors.textPrimary)),
              const SizedBox(height: 8),
              Text('Sign in to continue', style: kBody(color: colors.textSecondary)),
              const SizedBox(height: 48),

              // Phone field
              _Field(controller: _phone, hint: 'Mobile number (e.g. 9819579171)', type: TextInputType.phone),
              const SizedBox(height: 16),

              // OTP field
              if (_otpSent) ...[
                _Field(controller: _otp, hint: 'Enter OTP', type: TextInputType.number),
                const SizedBox(height: 16),
              ],

              // CTA
              GestureDetector(
                onTap: _loading ? null : (_otpSent ? _verify : _sendOtp),
                child: Container(
                  height: 52, width: double.infinity,
                  decoration: BoxDecoration(color: kAccent, borderRadius: BorderRadius.circular(rMD)),
                  child: Center(child: _loading
                    ? const SizedBox(width: 20, height: 20,
                        child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : Text(_otpSent ? 'Verify OTP' : 'Send OTP', style: kSubtitle(color: kDark)),
                  ),
                ),
              ),

              const Spacer(),
              Center(child: Text('v1.0.0 · AutoPredict', style: kCaption(color: colors.textSecondary))),
            ],
          ),
        ),
      ),
    );
  }
}

class _Field extends StatelessWidget {
  final TextEditingController controller;
  final String hint;
  final TextInputType type;
  const _Field({required this.controller, required this.hint, required this.type});

  @override
  Widget build(BuildContext context) {
    final colors = context.appColors;

    return TextField(
      controller: controller,
      keyboardType: type,
      style: TextStyle(color: colors.textPrimary),
      decoration: InputDecoration(
        hintText: hint,
        hintStyle: kBody(color: colors.textHint),
        filled: true, fillColor: colors.surface,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(rMD), borderSide: BorderSide.none),
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      ),
    );
  }
}
