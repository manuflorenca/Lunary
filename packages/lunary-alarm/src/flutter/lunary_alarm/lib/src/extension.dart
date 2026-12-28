import 'package:flet/flet.dart';

import 'lunary_alarm_service.dart';

class Extension extends FletExtension {
  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "LunaryAlarm":
        return LunaryAlarmService(control: control);
      default:
        return null;
    }
  }
}
