package com.manuflorenca.lunary_alarm;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.SystemClock;
import android.util.Log;

import java.util.HashMap;
import java.util.Map;

/**
 * Schedules, persists, fires, and restores Lunary study alarms using Android's
 * AlarmManager without requiring a permanent foreground service or waking Python.
 */
public class LunaryAlarmReceiver extends BroadcastReceiver {
    static final String TAG = "LunaryAlarm";
    static final String PREFS = "lunary_native_alarms_v1";
    static final String ACTION_FIRE_ALARM = "com.manuflorenca.lunary_alarm.ACTION_FIRE_ALARM";
    static final String ACTION_STOP_ALARM = "com.manuflorenca.lunary_alarm.ACTION_STOP_ALARM";

    static final String EXTRA_ID = "alarm_id";
    static final String EXTRA_TITLE = "title";
    static final String EXTRA_BODY = "body";
    static final String EXTRA_SOUND = "sound_res";
    static final String EXTRA_PLAY_SOUND = "play_sound";
    static final String EXTRA_VIBRATE = "vibrate";
    static final String EXTRA_REVISION = "revision";
    static final String EXTRA_TIMEOUT_MS = "timeout_ms";
    static final String EXTRA_STOP_LABEL = "stop_label";

    private static final String KEY_ACTIVE = "active";
    private static final String KEY_ID = "id";
    private static final String KEY_TRIGGER_WALL_MS = "trigger_wall_ms";
    private static final String KEY_ELAPSED_TARGET_MS = "elapsed_target_ms";
    private static final String KEY_TITLE = "title";
    private static final String KEY_BODY = "body";
    private static final String KEY_SOUND = "sound_res";
    private static final String KEY_PLAY_SOUND = "play_sound";
    private static final String KEY_VIBRATE = "vibrate";
    private static final String KEY_REVISION = "revision";
    private static final String KEY_TIMEOUT_MS = "timeout_ms";
    private static final String KEY_STOP_LABEL = "stop_label";

    public static Map<String, Object> scheduleAlarm(
            Context context,
            int alarmId,
            long triggerAtMs,
            long delayMs,
            String title,
            String body,
            String soundRes,
            boolean playSound,
            boolean vibrate,
            int revision,
            int timeoutMs,
            String stopLabel
    ) {
        Context appContext = context.getApplicationContext();
        Map<String, Object> result = new HashMap<>();
        AlarmManager am = (AlarmManager) appContext.getSystemService(Context.ALARM_SERVICE);
        if (am == null) {
            result.put("scheduled", false);
            result.put("mode", "unavailable");
            result.put("exact_allowed", false);
            return result;
        }

        long safeDelay = Math.max(1000L, delayMs);
        long nowWall = System.currentTimeMillis();
        long effectiveWall = triggerAtMs > nowWall ? triggerAtMs : (nowWall + safeDelay);
        long elapsedTarget = SystemClock.elapsedRealtime() + safeDelay;

        LunaryAlarmPlayer.ensureChannel(appContext);

        // Persist before scheduling so BOOT_COMPLETED / MY_PACKAGE_REPLACED / TIME_CHANGED match.
        SharedPreferences prefs = appContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        prefs.edit()
                .putBoolean(KEY_ACTIVE, true)
                .putInt(KEY_ID, alarmId)
                .putLong(KEY_TRIGGER_WALL_MS, effectiveWall)
                .putLong(KEY_ELAPSED_TARGET_MS, elapsedTarget)
                .putString(KEY_TITLE, title)
                .putString(KEY_BODY, body)
                .putString(KEY_SOUND, soundRes)
                .putBoolean(KEY_PLAY_SOUND, playSound)
                .putBoolean(KEY_VIBRATE, vibrate)
                .putInt(KEY_REVISION, revision)
                .putInt(KEY_TIMEOUT_MS, timeoutMs)
                .putString(KEY_STOP_LABEL, stopLabel)
                .apply();

        PendingIntent firePi = buildFirePendingIntent(
                appContext, alarmId, title, body, soundRes, playSound, vibrate, revision, timeoutMs, stopLabel);

        boolean exactAllowed = Build.VERSION.SDK_INT < Build.VERSION_CODES.S || am.canScheduleExactAlarms();
        String mode = "inexactAllowWhileIdle";
        boolean scheduled = false;

        if (exactAllowed) {
            try {
                PendingIntent showPi = buildShowPendingIntent(appContext, alarmId);
                AlarmManager.AlarmClockInfo info = new AlarmManager.AlarmClockInfo(effectiveWall, showPi);
                am.setAlarmClock(info, firePi);
                mode = "alarmClock";
                scheduled = true;
            } catch (SecurityException | IllegalStateException exc) {
                Log.w(TAG, "setAlarmClock_failed rev=" + revision + " err=" + exc.getClass().getSimpleName());
            }
            if (!scheduled) {
                try {
                    am.setExactAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, elapsedTarget, firePi);
                    mode = "exactAllowWhileIdle";
                    scheduled = true;
                } catch (SecurityException | IllegalStateException exc) {
                    Log.w(TAG, "setExact_failed rev=" + revision + " err=" + exc.getClass().getSimpleName());
                }
            }
        }

        if (!scheduled) {
            try {
                am.setAndAllowWhileIdle(AlarmManager.ELAPSED_REALTIME_WAKEUP, elapsedTarget, firePi);
                mode = "inexactAllowWhileIdle";
                scheduled = true;
            } catch (Exception exc) {
                Log.e(TAG, "setInexact_failed rev=" + revision + " err=" + exc.getClass().getSimpleName());
                mode = "failed";
            }
        }

        Log.i(TAG, "schedule_native rev=" + revision + " id=" + alarmId
                + " mode=" + mode + " exactAllowed=" + exactAllowed + " delayMs=" + safeDelay);

        result.put("scheduled", scheduled);
        result.put("mode", mode);
        result.put("exact_allowed", exactAllowed);
        return result;
    }

    public static boolean cancelAlarm(Context context, int alarmId) {
        Context appContext = context.getApplicationContext();
        clearPersisted(appContext);
        AlarmManager am = (AlarmManager) appContext.getSystemService(Context.ALARM_SERVICE);
        if (am != null) {
            Intent intent = new Intent(appContext, LunaryAlarmReceiver.class);
            intent.setAction(ACTION_FIRE_ALARM);
            PendingIntent pi = PendingIntent.getBroadcast(
                    appContext,
                    alarmId,
                    intent,
                    PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE
            );
            if (pi != null) {
                am.cancel(pi);
                pi.cancel();
            }
        }
        LunaryAlarmPlayer.stop(appContext, true);
        Log.i(TAG, "cancel_native id=" + alarmId);
        return true;
    }

    public static void clearPersisted(Context context) {
        SharedPreferences prefs = context.getApplicationContext()
                .getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        prefs.edit().putBoolean(KEY_ACTIVE, false).apply();
    }

    private static PendingIntent buildFirePendingIntent(
            Context context,
            int alarmId,
            String title,
            String body,
            String soundRes,
            boolean playSound,
            boolean vibrate,
            int revision,
            int timeoutMs,
            String stopLabel
    ) {
        Intent intent = new Intent(context, LunaryAlarmReceiver.class);
        intent.setAction(ACTION_FIRE_ALARM);
        intent.putExtra(EXTRA_ID, alarmId);
        intent.putExtra(EXTRA_TITLE, title);
        intent.putExtra(EXTRA_BODY, body);
        intent.putExtra(EXTRA_SOUND, soundRes);
        intent.putExtra(EXTRA_PLAY_SOUND, playSound);
        intent.putExtra(EXTRA_VIBRATE, vibrate);
        intent.putExtra(EXTRA_REVISION, revision);
        intent.putExtra(EXTRA_TIMEOUT_MS, timeoutMs);
        intent.putExtra(EXTRA_STOP_LABEL, stopLabel);
        return PendingIntent.getBroadcast(
                context,
                alarmId,
                intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
    }

    private static PendingIntent buildShowPendingIntent(Context context, int alarmId) {
        Intent launch = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
        if (launch == null) {
            launch = new Intent();
        }
        launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(
                context,
                alarmId + 40000,
                launch,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null) {
            return;
        }
        String action = intent.getAction();
        if (ACTION_STOP_ALARM.equals(action)) {
            Log.i(TAG, "receiver_stop_alarm");
            LunaryAlarmPlayer.stop(context, true);
            return;
        }
        if (ACTION_FIRE_ALARM.equals(action)) {
            SharedPreferences prefs = context.getApplicationContext()
                    .getSharedPreferences(PREFS, Context.MODE_PRIVATE);
            int rev = intent.getIntExtra(EXTRA_REVISION, 0);
            int savedRev = prefs.getInt(KEY_REVISION, -1);
            boolean active = prefs.getBoolean(KEY_ACTIVE, false);
            if (!active || (savedRev > 0 && rev > 0 && rev != savedRev)) {
                Log.i(TAG, "receiver_ignore_stale rev=" + rev + " savedRev=" + savedRev + " active=" + active);
                return;
            }
            clearPersisted(context);
            int id = intent.getIntExtra(EXTRA_ID, 7104);
            String title = intent.getStringExtra(EXTRA_TITLE);
            String body = intent.getStringExtra(EXTRA_BODY);
            String soundRes = intent.getStringExtra(EXTRA_SOUND);
            boolean playSound = intent.getBooleanExtra(EXTRA_PLAY_SOUND, true);
            boolean vibrate = intent.getBooleanExtra(EXTRA_VIBRATE, false);
            int timeoutMs = intent.getIntExtra(EXTRA_TIMEOUT_MS, 60000);
            String stopLabel = intent.getStringExtra(EXTRA_STOP_LABEL);
            LunaryAlarmPlayer.start(context, id, title, body, soundRes, playSound, vibrate, rev, timeoutMs, stopLabel);
            return;
        }
        if (Intent.ACTION_TIME_CHANGED.equals(action)
                || Intent.ACTION_TIMEZONE_CHANGED.equals(action)) {
            reschedulePersisted(context, true);
            return;
        }
        if (Intent.ACTION_BOOT_COMPLETED.equals(action)
                || Intent.ACTION_MY_PACKAGE_REPLACED.equals(action)
                || "android.intent.action.QUICKBOOT_POWERON".equals(action)
                || "com.htc.intent.action.QUICKBOOT_POWERON".equals(action)) {
            reschedulePersisted(context, false);
        }
    }

    private static void reschedulePersisted(Context context, boolean preferMonotonic) {
        SharedPreferences prefs = context.getApplicationContext()
                .getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        if (!prefs.getBoolean(KEY_ACTIVE, false)) {
            return;
        }
        long nowWall = System.currentTimeMillis();
        long remaining;
        if (preferMonotonic) {
            long elapsedTarget = prefs.getLong(KEY_ELAPSED_TARGET_MS, 0L);
            remaining = elapsedTarget > 0L
                    ? (elapsedTarget - SystemClock.elapsedRealtime())
                    : (prefs.getLong(KEY_TRIGGER_WALL_MS, 0L) - nowWall);
        } else {
            remaining = prefs.getLong(KEY_TRIGGER_WALL_MS, 0L) - nowWall;
        }
        if (remaining <= 1000L) {
            // Do not fire stale expired alarms after long reboot/downtime.
            Log.i(TAG, "reschedule_discard_expired remainingMs=" + remaining);
            clearPersisted(context);
            return;
        }
        long nextWall = nowWall + remaining;
        scheduleAlarm(
                context,
                prefs.getInt(KEY_ID, 7104),
                nextWall,
                remaining,
                prefs.getString(KEY_TITLE, "Lunary 🌙"),
                prefs.getString(KEY_BODY, ""),
                prefs.getString(KEY_SOUND, "lunary_focus"),
                prefs.getBoolean(KEY_PLAY_SOUND, true),
                prefs.getBoolean(KEY_VIBRATE, false),
                prefs.getInt(KEY_REVISION, 0),
                prefs.getInt(KEY_TIMEOUT_MS, 60000),
                prefs.getString(KEY_STOP_LABEL, "Parar alarme")
        );
    }
}
