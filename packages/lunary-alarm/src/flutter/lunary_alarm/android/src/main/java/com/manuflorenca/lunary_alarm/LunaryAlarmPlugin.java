package com.manuflorenca.lunary_alarm;

import android.app.AlarmManager;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.media.AudioManager;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;
import android.util.Log;

import androidx.annotation.NonNull;
import androidx.core.app.NotificationManagerCompat;

import java.util.HashMap;
import java.util.Map;

import io.flutter.embedding.engine.plugins.FlutterPlugin;
import io.flutter.plugin.common.MethodCall;
import io.flutter.plugin.common.MethodChannel;

/**
 * Flutter plugin exposing native Android alarm scheduling, USAGE_ALARM playback,
 * system diagnostics, and safe Settings deep-links to Lunary's Python layer.
 */
public class LunaryAlarmPlugin implements FlutterPlugin, MethodChannel.MethodCallHandler {
    private static final String CHANNEL_NAME = "com.manuflorenca.lunary/alarm";
    private MethodChannel channel;
    private Context appContext;

    @Override
    public void onAttachedToEngine(@NonNull FlutterPluginBinding binding) {
        appContext = binding.getApplicationContext();
        channel = new MethodChannel(binding.getBinaryMessenger(), CHANNEL_NAME);
        channel.setMethodCallHandler(this);
        LunaryAlarmPlayer.ensureChannel(appContext);
    }

    @Override
    public void onDetachedFromEngine(@NonNull FlutterPluginBinding binding) {
        if (channel != null) {
            channel.setMethodCallHandler(null);
            channel = null;
        }
        appContext = null;
    }

    @Override
    public void onMethodCall(@NonNull MethodCall call, @NonNull MethodChannel.Result result) {
        if (appContext == null) {
            result.error("NO_CONTEXT", "Android application context unavailable", null);
            return;
        }
        try {
            switch (call.method) {
                case "scheduleAlarm":
                    handleScheduleAlarm(call, result);
                    break;
                case "ringNow":
                    handleRingNow(call, result);
                    break;
                case "cancelAlarm":
                    int cancelId = getInt(call, "id", 7104);
                    result.success(LunaryAlarmReceiver.cancelAlarm(appContext, cancelId));
                    break;
                case "stopAlarm":
                    LunaryAlarmPlayer.stop(appContext, true);
                    result.success(true);
                    break;
                case "getDiagnostics":
                    result.success(collectDiagnostics(appContext));
                    break;
                case "openExactAlarmSettings":
                    result.success(openExactAlarmSettings(appContext));
                    break;
                case "openNotificationSettings":
                    result.success(openNotificationSettings(appContext));
                    break;
                case "openBatterySettings":
                    result.success(openBatterySettings(appContext));
                    break;
                default:
                    result.notImplemented();
                    break;
            }
        } catch (Exception exc) {
            Log.e(LunaryAlarmPlayer.TAG, "method_error method=" + call.method + " err=" + exc.getClass().getSimpleName());
            result.error("ALARM_ERROR", exc.getMessage(), null);
        }
    }

    private void handleScheduleAlarm(MethodCall call, MethodChannel.Result result) {
        int id = getInt(call, "id", 7104);
        long triggerAtMs = getLong(call, "trigger_at_ms", 0L);
        long delayMs = getLong(call, "delay_ms", 1000L);
        String title = getString(call, "title", "Lunary 🌙");
        String body = getString(call, "body", "");
        String soundRes = getString(call, "sound_res", "lunary_focus");
        boolean playSound = getBool(call, "play_sound", true);
        boolean vibrate = getBool(call, "vibrate", false);
        int revision = getInt(call, "revision", 0);
        int timeoutMs = getInt(call, "timeout_ms", 60000);
        String stopLabel = getString(call, "stop_label", "Parar alarme");

        result.success(LunaryAlarmReceiver.scheduleAlarm(
                appContext, id, triggerAtMs, delayMs, title, body,
                soundRes, playSound, vibrate, revision, timeoutMs, stopLabel));
    }

    private void handleRingNow(MethodCall call, MethodChannel.Result result) {
        int id = getInt(call, "id", 7104);
        String title = getString(call, "title", "Lunary 🌙");
        String body = getString(call, "body", "");
        String soundRes = getString(call, "sound_res", "lunary_focus");
        boolean playSound = getBool(call, "play_sound", true);
        boolean vibrate = getBool(call, "vibrate", false);
        int revision = getInt(call, "revision", 0);
        int timeoutMs = getInt(call, "timeout_ms", 60000);
        String stopLabel = getString(call, "stop_label", "Parar alarme");

        // Cancel pending broadcast for this alarm so it cannot double-fire after foreground completion.
        LunaryAlarmReceiver.clearPersisted(appContext);
        AlarmManager am = (AlarmManager) appContext.getSystemService(Context.ALARM_SERVICE);
        if (am != null) {
            Intent intent = new Intent(appContext, LunaryAlarmReceiver.class);
            intent.setAction(LunaryAlarmReceiver.ACTION_FIRE_ALARM);
            android.app.PendingIntent pi = android.app.PendingIntent.getBroadcast(
                    appContext,
                    id,
                    intent,
                    android.app.PendingIntent.FLAG_NO_CREATE | android.app.PendingIntent.FLAG_IMMUTABLE
            );
            if (pi != null) {
                am.cancel(pi);
                pi.cancel();
            }
        }

        boolean started = LunaryAlarmPlayer.start(
                appContext, id, title, body, soundRes, playSound, vibrate, revision, timeoutMs, stopLabel);
        Map<String, Object> out = new HashMap<>();
        out.put("ringing", started);
        out.put("supported", true);
        result.success(out);
    }

    private static Map<String, Object> collectDiagnostics(Context context) {
        Map<String, Object> info = new HashMap<>();
        info.put("supported", true);
        info.put("sdk_int", Build.VERSION.SDK_INT);
        info.put("manufacturer", Build.MANUFACTURER != null ? Build.MANUFACTURER : "");
        info.put("model", Build.MODEL != null ? Build.MODEL : "");

        boolean notifEnabled = NotificationManagerCompat.from(context).areNotificationsEnabled();
        info.put("notifications_enabled", notifEnabled);

        AlarmManager am = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        boolean exactAllowed = true;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            exactAllowed = am != null && am.canScheduleExactAlarms();
        }
        info.put("exact_alarms_allowed", exactAllowed);

        AudioManager audio = (AudioManager) context.getSystemService(Context.AUDIO_SERVICE);
        if (audio != null) {
            info.put("alarm_volume", audio.getStreamVolume(AudioManager.STREAM_ALARM));
            info.put("alarm_max_volume", audio.getStreamMaxVolume(AudioManager.STREAM_ALARM));
            int rm = audio.getRingerMode();
            String ringer = rm == AudioManager.RINGER_MODE_SILENT ? "silent"
                    : rm == AudioManager.RINGER_MODE_VIBRATE ? "vibrate" : "normal";
            info.put("ringer_mode", ringer);
        }

        NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null) {
            int filter = nm.getCurrentInterruptionFilter();
            String dnd = filter == NotificationManager.INTERRUPTION_FILTER_ALL ? "off"
                    : filter == NotificationManager.INTERRUPTION_FILTER_NONE ? "total_silence"
                    : filter == NotificationManager.INTERRUPTION_FILTER_ALARMS ? "alarms_only"
                    : filter == NotificationManager.INTERRUPTION_FILTER_PRIORITY ? "priority"
                    : "unknown";
            info.put("dnd_mode", dnd);
            info.put("dnd_blocks_alarms", filter == NotificationManager.INTERRUPTION_FILTER_NONE);

            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                LunaryAlarmPlayer.ensureChannel(context);
                NotificationChannel ch = nm.getNotificationChannel(LunaryAlarmPlayer.CHANNEL_ID);
                if (ch != null) {
                    info.put("alarm_channel_blocked", ch.getImportance() == NotificationManager.IMPORTANCE_NONE);
                    info.put("alarm_channel_importance", ch.getImportance());
                }
            }
        }

        PowerManager pm = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
        if (pm != null) {
            info.put("ignoring_battery_optimizations", pm.isIgnoringBatteryOptimizations(context.getPackageName()));
            info.put("power_save_mode", pm.isPowerSaveMode());
        }

        info.put("active_alarm_ringing", LunaryAlarmPlayer.isRinging());
        info.put("last_triggered_revision", LunaryAlarmPlayer.getLastTriggeredRevision());
        info.put("elapsed_realtime_ms", android.os.SystemClock.elapsedRealtime());
        try {
            info.put("boot_count", Settings.Global.getInt(context.getContentResolver(), Settings.Global.BOOT_COUNT, -1));
        } catch (Exception ignored) {
            info.put("boot_count", -1);
        }
        return info;
    }

    private static boolean launchSettings(Context context, Intent intent) {
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            context.startActivity(intent);
            return true;
        } catch (Exception exc) {
            return false;
        }
    }

    private static boolean openExactAlarmSettings(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            Intent intent = new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM);
            intent.setData(Uri.parse("package:" + context.getPackageName()));
            if (launchSettings(context, intent)) {
                return true;
            }
        }
        return openAppDetails(context);
    }

    private static boolean openNotificationSettings(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Intent intent = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
            intent.putExtra(Settings.EXTRA_APP_PACKAGE, context.getPackageName());
            if (launchSettings(context, intent)) {
                return true;
            }
        }
        return openAppDetails(context);
    }

    private static boolean openBatterySettings(Context context) {
        // Opens the general system battery optimization screen (no restricted Play permission required).
        Intent intent = new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS);
        if (launchSettings(context, intent)) {
            return true;
        }
        return openAppDetails(context);
    }

    private static boolean openAppDetails(Context context) {
        Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
        intent.setData(Uri.parse("package:" + context.getPackageName()));
        return launchSettings(context, intent);
    }

    private static int getInt(MethodCall call, String key, int def) {
        Number n = call.argument(key);
        return n != null ? n.intValue() : def;
    }

    private static long getLong(MethodCall call, String key, long def) {
        Number n = call.argument(key);
        return n != null ? n.longValue() : def;
    }

    private static boolean getBool(MethodCall call, String key, boolean def) {
        Boolean b = call.argument(key);
        return b != null ? b : def;
    }

    private static String getString(MethodCall call, String key, String def) {
        String s = call.argument(key);
        return s != null ? s : def;
    }
}
