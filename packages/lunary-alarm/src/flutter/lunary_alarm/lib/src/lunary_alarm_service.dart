import 'dart:io' show Platform;

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/services.dart';

class LunaryAlarmService extends FletService {
  static const MethodChannel _channel =
      MethodChannel("com.manuflorenca.lunary/alarm");

  LunaryAlarmService({required super.control});

  bool get _isAndroid => !kIsWeb && Platform.isAndroid;

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    if (!_isAndroid) {
      if (name == "get_diagnostics") {
        return <String, dynamic>{"supported": false};
      }
      if (name == "schedule_alarm") {
        return <String, dynamic>{"scheduled": false, "supported": false};
      }
      if (name == "ring_now") {
        return <String, dynamic>{"ringing": false, "supported": false};
      }
      return false;
    }

    final Map<String, dynamic> payload = args is Map
        ? Map<String, dynamic>.from(args)
        : <String, dynamic>{};

    switch (name) {
      case "schedule_alarm":
        return await _channel.invokeMethod("scheduleAlarm", payload);
      case "ring_now":
        return await _channel.invokeMethod("ringNow", payload);
      case "cancel_alarm":
        return await _channel.invokeMethod("cancelAlarm", payload);
      case "stop_alarm":
        return await _channel.invokeMethod("stopAlarm");
      case "get_diagnostics":
        return await _channel.invokeMethod("getDiagnostics");
      case "open_exact_alarm_settings":
        return await _channel.invokeMethod("openExactAlarmSettings");
      case "open_notification_settings":
        return await _channel.invokeMethod("openNotificationSettings");
      case "open_battery_settings":
        return await _channel.invokeMethod("openBatterySettings");
      default:
        throw Exception("Unknown LunaryAlarm method: $name");
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
