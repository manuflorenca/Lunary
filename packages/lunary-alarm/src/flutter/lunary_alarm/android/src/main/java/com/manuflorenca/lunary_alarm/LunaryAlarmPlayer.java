package com.manuflorenca.lunary_alarm;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.res.AssetFileDescriptor;
import android.graphics.Color;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.PowerManager;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.os.VibratorManager;
import android.util.Log;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;

/**
 * Plays study completion alarms directly on Android's ALARM audio stream
 * (AudioAttributes.USAGE_ALARM) so silent/vibrate ringer modes and Android 15+
 * NotificationManager sound overrides do not silence Lunary alarms, while still
 * respecting alarm volume = 0 and Do Not Disturb policies.
 */
public final class LunaryAlarmPlayer {
    static final String TAG = "LunaryAlarm";
    static final String CHANNEL_ID = "lunary_native_alarm_v1";
    static final String CHANNEL_NAME = "Alarmes do Lunary";
    static final int ACCENT_COLOR = Color.parseColor("#7C5C9E");
    private static final long[] VIBRATION_PATTERN = new long[]{0, 400, 250, 400, 250, 600, 600};

    private static final Object LOCK = new Object();
    private static final Handler MAIN_HANDLER = new Handler(Looper.getMainLooper());

    private static MediaPlayer mediaPlayer;
    private static AudioFocusRequest audioFocusRequest;
    private static PowerManager.WakeLock wakeLock;
    private static Runnable autoStopRunnable;
    private static boolean ringing = false;
    private static int activeNotificationId = -1;
    private static int lastTriggeredRevision = -1;
    private static long lastTriggeredAtMs = 0L;

    private LunaryAlarmPlayer() {}

    public static boolean isRinging() {
        synchronized (LOCK) {
            return ringing;
        }
    }

    public static int getLastTriggeredRevision() {
        synchronized (LOCK) {
            return lastTriggeredRevision;
        }
    }

    public static void ensureChannel(Context context) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.O) {
            return;
        }
        NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) {
            return;
        }
        NotificationChannel existing = nm.getNotificationChannel(CHANNEL_ID);
        if (existing != null) {
            return;
        }
        NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID,
                CHANNEL_NAME,
                NotificationManager.IMPORTANCE_HIGH
        );
        // Sound and vibration are handled directly via MediaPlayer (USAGE_ALARM) and Vibrator
        // to avoid duplicate audio and bypass NotificationManager silent-mode muting.
        channel.setSound(null, null);
        channel.enableVibration(false);
        channel.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
        channel.setShowBadge(true);
        nm.createNotificationChannel(channel);
    }

    public static boolean start(
            Context context,
            int notificationId,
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
        int boundedTimeout = Math.max(5000, Math.min(180000, timeoutMs));
        long now = System.currentTimeMillis();

        synchronized (LOCK) {
            // Idempotency guard: prevent duplicate rings for the same phase revision.
            if (revision > 0 && revision == lastTriggeredRevision && (now - lastTriggeredAtMs) < 120000L) {
                Log.i(TAG, "skip_duplicate rev=" + revision + " id=" + notificationId);
                return false;
            }
            stopLocked(appContext, false);
            lastTriggeredRevision = revision;
            lastTriggeredAtMs = now;
            activeNotificationId = notificationId;

            ensureChannel(appContext);
            if (playSound || vibrate) {
                acquireWakeLockLocked(appContext, boundedTimeout + 2000L);
            }

            AudioManager am = (AudioManager) appContext.getSystemService(Context.AUDIO_SERVICE);
            int alarmVol = am != null ? am.getStreamVolume(AudioManager.STREAM_ALARM) : 1;
            boolean dndBlocks = isDndBlockingAlarms(appContext);

            Log.i(TAG, "ring_start rev=" + revision + " id=" + notificationId
                    + " playSound=" + playSound + " alarmVol=" + alarmVol
                    + " dndBlocks=" + dndBlocks + " vibrate=" + vibrate + " soundRes=" + soundRes);

            boolean audioStarted = false;
            if (playSound && !dndBlocks && alarmVol > 0) {
                audioStarted = startAudioLocked(appContext, am, soundRes);
            }
            if (vibrate && !dndBlocks) {
                startVibration(appContext);
            }

            postNotification(appContext, notificationId, title, body, stopLabel, playSound || vibrate);
            ringing = audioStarted || vibrate;

            if (ringing) {
                final Context ctxRef = appContext;
                final int idRef = notificationId;
                autoStopRunnable = () -> {
                    Log.i(TAG, "auto_stop id=" + idRef);
                    stop(ctxRef, false);
                };
                MAIN_HANDLER.postDelayed(autoStopRunnable, boundedTimeout);
            }
            return ringing;
        }
    }

    public static void stop(Context context, boolean cancelNotification) {
        Context appContext = context.getApplicationContext();
        synchronized (LOCK) {
            stopLocked(appContext, cancelNotification);
        }
    }

    private static void stopLocked(Context appContext, boolean cancelNotification) {
        if (autoStopRunnable != null) {
            MAIN_HANDLER.removeCallbacks(autoStopRunnable);
            autoStopRunnable = null;
        }
        if (mediaPlayer != null) {
            try {
                if (mediaPlayer.isPlaying()) {
                    mediaPlayer.stop();
                }
            } catch (Exception ignored) {
            }
            try {
                mediaPlayer.reset();
            } catch (Exception ignored) {
            }
            try {
                mediaPlayer.release();
            } catch (Exception ignored) {
            }
            mediaPlayer = null;
        }
        abandonAudioFocusLocked(appContext);
        stopVibration(appContext);
        releaseWakeLockLocked();
        ringing = false;
        if (cancelNotification && activeNotificationId > 0) {
            try {
                NotificationManagerCompat.from(appContext).cancel(activeNotificationId);
            } catch (Exception ignored) {
            }
        }
    }

    private static boolean isDndBlockingAlarms(Context context) {
        NotificationManager nm = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) {
            return false;
        }
        int filter = nm.getCurrentInterruptionFilter();
        return filter == NotificationManager.INTERRUPTION_FILTER_NONE;
    }

    private static boolean startAudioLocked(Context context, AudioManager am, String soundRes) {
        AudioAttributes attrs = new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_ALARM)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build();

        requestAudioFocusLocked(am, attrs);

        MediaPlayer player = new MediaPlayer();
        player.setAudioAttributes(attrs);
        player.setLooping(true);

        boolean loaded = false;
        if (soundRes != null && !soundRes.isEmpty()) {
            int resId = context.getResources().getIdentifier(soundRes, "raw", context.getPackageName());
            if (resId != 0) {
                try (AssetFileDescriptor afd = context.getResources().openRawResourceFd(resId)) {
                    if (afd != null) {
                        player.setDataSource(afd.getFileDescriptor(), afd.getStartOffset(), afd.getLength());
                        loaded = true;
                    }
                } catch (Exception exc) {
                    Log.w(TAG, "raw_load_failed res=" + soundRes + " err=" + exc.getClass().getSimpleName());
                }
            }
        }

        if (!loaded) {
            Uri fallback = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_ALARM);
            if (fallback == null) {
                fallback = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION);
            }
            if (fallback != null) {
                try {
                    player.reset();
                    player.setAudioAttributes(attrs);
                    player.setLooping(true);
                    player.setDataSource(context, fallback);
                    loaded = true;
                } catch (Exception exc) {
                    Log.w(TAG, "fallback_load_failed err=" + exc.getClass().getSimpleName());
                }
            }
        }

        if (!loaded) {
            player.release();
            abandonAudioFocusLocked(context);
            return false;
        }

        try {
            player.prepare();
            player.start();
            mediaPlayer = player;
            return true;
        } catch (Exception exc) {
            Log.e(TAG, "audio_play_failed err=" + exc.getClass().getSimpleName());
            try {
                player.release();
            } catch (Exception ignored) {
            }
            abandonAudioFocusLocked(context);
            return false;
        }
    }

    private static void requestAudioFocusLocked(AudioManager am, AudioAttributes attrs) {
        if (am == null) {
            return;
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                audioFocusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK)
                        .setAudioAttributes(attrs)
                        .setAcceptsDelayedFocusGain(false)
                        .setWillPauseWhenDucked(false)
                        .build();
                am.requestAudioFocus(audioFocusRequest);
            } else {
                am.requestAudioFocus(null, AudioManager.STREAM_ALARM, AudioManager.AUDIOFOCUS_GAIN_TRANSIENT_MAY_DUCK);
            }
        } catch (Exception exc) {
            Log.w(TAG, "audio_focus_failed err=" + exc.getClass().getSimpleName());
        }
    }

    private static void abandonAudioFocusLocked(Context context) {
        AudioManager am = (AudioManager) context.getSystemService(Context.AUDIO_SERVICE);
        if (am == null) {
            return;
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                if (audioFocusRequest != null) {
                    am.abandonAudioFocusRequest(audioFocusRequest);
                    audioFocusRequest = null;
                }
            } else {
                am.abandonAudioFocus(null);
            }
        } catch (Exception ignored) {
        }
    }

    private static Vibrator getVibrator(Context context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            VibratorManager vm = (VibratorManager) context.getSystemService(Context.VIBRATOR_MANAGER_SERVICE);
            return vm != null ? vm.getDefaultVibrator() : null;
        }
        return (Vibrator) context.getSystemService(Context.VIBRATOR_SERVICE);
    }

    @SuppressWarnings("deprecation")
    private static void startVibration(Context context) {
        Vibrator vibrator = getVibrator(context);
        if (vibrator == null || !vibrator.hasVibrator()) {
            return;
        }
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                VibrationEffect effect = VibrationEffect.createWaveform(VIBRATION_PATTERN, 0);
                VibrationAttributes attrs = new VibrationAttributes.Builder()
                        .setUsage(VibrationAttributes.USAGE_ALARM)
                        .build();
                vibrator.vibrate(effect, attrs);
            } else if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                VibrationEffect effect = VibrationEffect.createWaveform(VIBRATION_PATTERN, 0);
                AudioAttributes attrs = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_ALARM)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                        .build();
                vibrator.vibrate(effect, attrs);
            } else {
                vibrator.vibrate(VIBRATION_PATTERN, 0);
            }
        } catch (Exception exc) {
            Log.w(TAG, "vibrate_failed err=" + exc.getClass().getSimpleName());
        }
    }

    private static void stopVibration(Context context) {
        Vibrator vibrator = getVibrator(context);
        if (vibrator != null) {
            try {
                vibrator.cancel();
            } catch (Exception ignored) {
            }
        }
    }

    private static void acquireWakeLockLocked(Context context, long durationMs) {
        releaseWakeLockLocked();
        try {
            PowerManager pm = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
            if (pm != null) {
                wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Lunary:AlarmPlayback");
                wakeLock.setReferenceCounted(false);
                wakeLock.acquire(durationMs);
            }
        } catch (Exception exc) {
            Log.w(TAG, "wakelock_failed err=" + exc.getClass().getSimpleName());
        }
    }

    private static void releaseWakeLockLocked() {
        if (wakeLock != null) {
            try {
                if (wakeLock.isHeld()) {
                    wakeLock.release();
                }
            } catch (Exception ignored) {
            }
            wakeLock = null;
        }
    }

    private static void postNotification(
            Context context,
            int notificationId,
            String title,
            String body,
            String stopLabel,
            boolean showStopAction
    ) {
        try {
            NotificationManagerCompat nm = NotificationManagerCompat.from(context);
            if (!nm.areNotificationsEnabled()) {
                return;
            }
            int iconRes = context.getResources().getIdentifier(
                    "ic_lunary_notification", "drawable", context.getPackageName());
            if (iconRes == 0) {
                iconRes = context.getApplicationInfo().icon;
            }

            int piFlags = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE;

            Intent stopIntent = new Intent(context, LunaryAlarmReceiver.class);
            stopIntent.setAction(LunaryAlarmReceiver.ACTION_STOP_ALARM);
            stopIntent.putExtra(LunaryAlarmReceiver.EXTRA_ID, notificationId);
            PendingIntent stopPi = PendingIntent.getBroadcast(context, notificationId + 10000, stopIntent, piFlags);

            Intent deleteIntent = new Intent(context, LunaryAlarmReceiver.class);
            deleteIntent.setAction(LunaryAlarmReceiver.ACTION_STOP_ALARM);
            deleteIntent.putExtra(LunaryAlarmReceiver.EXTRA_ID, notificationId);
            PendingIntent deletePi = PendingIntent.getBroadcast(context, notificationId + 20000, deleteIntent, piFlags);

            PendingIntent contentPi = stopPi;
            Intent launch = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
            if (launch != null) {
                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                contentPi = PendingIntent.getActivity(context, notificationId + 30000, launch, piFlags);
            }

            String safeStopLabel = (stopLabel != null && !stopLabel.isEmpty()) ? stopLabel : "Parar alarme";
            NotificationCompat.Builder builder = new NotificationCompat.Builder(context, CHANNEL_ID)
                    .setSmallIcon(iconRes)
                    .setColor(ACCENT_COLOR)
                    .setContentTitle(title != null && !title.isEmpty() ? title : "Lunary 🌙")
                    .setContentText(body != null ? body : "")
                    .setPriority(NotificationCompat.PRIORITY_HIGH)
                    .setCategory(NotificationCompat.CATEGORY_ALARM)
                    .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
                    .setAutoCancel(true)
                    .setSilent(true)
                    .setContentIntent(contentPi)
                    .setDeleteIntent(deletePi);

            if (showStopAction) {
                builder.addAction(0, safeStopLabel, stopPi);
            }

            nm.notify(notificationId, builder.build());
        } catch (SecurityException exc) {
            Log.w(TAG, "notify_security_exception err=" + exc.getMessage());
        } catch (Exception exc) {
            Log.w(TAG, "notify_failed err=" + exc.getClass().getSimpleName());
        }
    }
}
