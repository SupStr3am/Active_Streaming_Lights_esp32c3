package at.kaindorfgames.djitally;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;

import org.eclipse.paho.client.mqttv3.IMqttActionListener;
import org.eclipse.paho.client.mqttv3.MqttAsyncClient;
import org.eclipse.paho.client.mqttv3.MqttCallbackExtended;
import org.eclipse.paho.client.mqttv3.MqttConnectOptions;
import org.eclipse.paho.client.mqttv3.MqttException;
import org.eclipse.paho.client.mqttv3.MqttMessage;
import org.eclipse.paho.client.mqttv3.persist.MemoryPersistence;
import org.json.JSONException;
import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

public class BorderService extends Service {
    public static final String ACTION_START = "at.kaindorfgames.djitally.START";
    public static final String ACTION_UPDATE = "at.kaindorfgames.djitally.UPDATE";
    public static final String EXTRA_THICKNESS = "thickness";
    public static final String EXTRA_COLOR = "color";
    public static final String EXTRA_BROKER = "broker";
    public static final String EXTRA_PORT = "port";
    public static final String EXTRA_TOPIC = "topic";
    public static final String EXTRA_USERNAME = "username";
    public static final String EXTRA_PASSWORD = "password";
    public static final String EXTRA_MESSAGE_FORMAT = "message_format";

    private static final String TAG = "BorderService";
    private static final String CHANNEL_ID = "tally_border";
    private static final String PREFERENCES = "tally_settings";
    private static final String PREFERENCE_ASSIGNED_TOPIC = "assigned_topic";
    private static final int NOTIFICATION_ID = 1;
    private static final long RECONNECT_DELAY_MS = 5000;
    private static final String FORMAT_JSON = "json";

    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable reconnectRunnable = this::connectMqtt;
    private WindowManager windowManager;
    private NotificationManager notificationManager;
    private BorderView borderView;
    private MqttAsyncClient mqttClient;
    private String broker;
    private int port;
    private String registrationTopic;
    private String username;
    private String password;
    private String messageFormat;
    private String deviceId;
    private String responseTopic;
    private String tallyTopic;
    private int thickness = 6;
    private int color = Color.RED;
    private boolean connecting;
    private boolean stopping;

    @Override
    public void onCreate() {
        super.onCreate();
        windowManager = (WindowManager) getSystemService(WINDOW_SERVICE);
        notificationManager = getSystemService(NotificationManager.class);
        createNotificationChannel();
        startForeground(NOTIFICATION_ID, buildNotification("Overlay active; waiting for MQTT"));
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent == null) {
            return START_NOT_STICKY;
        }

        if (intent.hasExtra(EXTRA_THICKNESS)) {
            thickness = Math.max(1, Math.min(40, intent.getIntExtra(EXTRA_THICKNESS, 6)));
        }
        if (intent.hasExtra(EXTRA_COLOR)) {
            color = intent.getIntExtra(EXTRA_COLOR, Color.RED);
        }

        if (ACTION_START.equals(intent.getAction())) {
            broker = intent.getStringExtra(EXTRA_BROKER);
            port = intent.getIntExtra(EXTRA_PORT, 1883);
            registrationTopic = intent.getStringExtra(EXTRA_TOPIC);
            username = intent.getStringExtra(EXTRA_USERNAME);
            password = intent.getStringExtra(EXTRA_PASSWORD);
            messageFormat = intent.getStringExtra(EXTRA_MESSAGE_FORMAT);
            deviceId = getRegistrationDeviceId();
            responseTopic = registrationTopic + "/" + deviceId;
            showBorder();
            updateNotification("Registering with MQTT broker");
            connectMqtt();
        } else if (ACTION_UPDATE.equals(intent.getAction())) {
            if (borderView != null) {
                borderView.setThickness(thickness);
                borderView.setColor(color);
            }
        }

        return START_NOT_STICKY;
    }

    private String getRegistrationDeviceId() {
        String androidId = Settings.Secure.getString(
                getContentResolver(), Settings.Secure.ANDROID_ID);
        if (androidId != null && !androidId.trim().isEmpty()) {
            return androidId;
        }

        android.content.SharedPreferences prefs =
                getSharedPreferences(PREFERENCES, MODE_PRIVATE);
        String id = prefs.getString("device_id", null);
        if (id == null) {
            id = UUID.randomUUID().toString().replace("-", "").substring(0, 16);
            prefs.edit().putString("device_id", id).apply();
        }
        return id;
    }

    private void connectMqtt() {
        if (stopping || connecting || (mqttClient != null && mqttClient.isConnected())) {
            return;
        }

        try {
            if (mqttClient == null) {
                String serverUri = "tcp://" + broker + ":" + port;
                mqttClient = new MqttAsyncClient(
                        serverUri, "dji-" + deviceId, new MemoryPersistence());
                mqttClient.setCallback(new MqttCallbackExtended() {
                    @Override
                    public void connectComplete(boolean reconnect, String serverURI) {
                        if (!stopping) {
                            onMqttConnected();
                        }
                    }

                    @Override
                    public void connectionLost(Throwable cause) {
                        if (stopping) {
                            return;
                        }
                        Log.w(TAG, "MQTT connection lost", cause);
                        setLive(false);
                        updateNotification("MQTT disconnected; reconnecting");
                    }

                    @Override
                    public void messageArrived(String topic, MqttMessage message) {
                        handleMqttMessage(topic, message.getPayload());
                    }

                    @Override
                    public void deliveryComplete(
                            org.eclipse.paho.client.mqttv3.IMqttDeliveryToken token) {
                    }
                });
            }

            MqttConnectOptions options = new MqttConnectOptions();
            options.setAutomaticReconnect(true);
            options.setCleanSession(true);
            options.setConnectionTimeout(10);
            options.setKeepAliveInterval(30);
            if (username != null && !username.isEmpty()) {
                options.setUserName(username);
            }
            if (password != null && !password.isEmpty()) {
                options.setPassword(password.toCharArray());
            }

            connecting = true;
            mqttClient.connect(options, null, new IMqttActionListener() {
                @Override
                public void onSuccess(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken) {
                    connecting = false;
                }

                @Override
                public void onFailure(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken,
                        Throwable exception) {
                    connecting = false;
                    if (!stopping) {
                        Log.e(TAG, "MQTT connection failed", exception);
                        updateNotification("MQTT connection failed; retrying");
                        scheduleReconnect();
                    }
                }
            });
        } catch (MqttException exception) {
            connecting = false;
            Log.e(TAG, "Unable to initialize MQTT connection", exception);
            updateNotification("MQTT connection failed; retrying");
            scheduleReconnect();
        } catch (IllegalArgumentException exception) {
            connecting = false;
            Log.e(TAG, "Invalid MQTT broker configuration", exception);
            updateNotification("Invalid MQTT broker address or client ID");
        }
    }

    private void onMqttConnected() {
        if (mqttClient == null || stopping) {
            return;
        }
        setLive(false);
        updateNotification("Connected; registering tally device");

        try {
            mqttClient.subscribe(responseTopic, 0, null, new IMqttActionListener() {
                @Override
                public void onSuccess(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken) {
                    publishRegistration();
                }

                @Override
                public void onFailure(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken,
                        Throwable exception) {
                    Log.e(TAG, "Unable to subscribe to registration response topic", exception);
                    updateNotification("MQTT registration subscription failed");
                }
            });
        } catch (MqttException exception) {
            Log.e(TAG, "Unable to subscribe to registration response topic", exception);
            updateNotification("MQTT registration subscription failed");
        }
    }

    private void publishRegistration() {
        if (mqttClient == null || !mqttClient.isConnected() || stopping) {
            return;
        }

        try {
            JSONObject request = new JSONObject();
            request.put("mac", deviceId);
            MqttMessage message = new MqttMessage(
                    request.toString().getBytes(StandardCharsets.UTF_8));
            message.setQos(0);
            mqttClient.publish(registrationTopic, message, null, new IMqttActionListener() {
                @Override
                public void onSuccess(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken) {
                    updateNotification("Registration sent; waiting for tally topic");
                }

                @Override
                public void onFailure(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken,
                        Throwable exception) {
                    Log.e(TAG, "Unable to publish MQTT registration", exception);
                    updateNotification("MQTT registration failed");
                }
            });
        } catch (JSONException | MqttException exception) {
            Log.e(TAG, "Unable to create or publish MQTT registration", exception);
            updateNotification("MQTT registration failed");
        }
    }

    private void handleMqttMessage(String topic, byte[] payload) {
        String content = new String(payload, StandardCharsets.UTF_8);
        if (responseTopic != null && responseTopic.equals(topic)) {
            handleRegistrationResponse(content);
            return;
        }
        if (tallyTopic != null && tallyTopic.equals(topic)) {
            handleTallyState(content);
        }
    }

    private void handleRegistrationResponse(String content) {
        try {
            JSONObject response = new JSONObject(content);
            String assignedTopic = response.optString("topic", "").trim();
            if (assignedTopic.isEmpty() || assignedTopic.contains("#")
                    || assignedTopic.contains("+")) {
                Log.e(TAG, "Registration response did not contain a valid tally topic");
                updateNotification("Invalid MQTT registration response");
                return;
            }

            tallyTopic = assignedTopic;
            getSharedPreferences(PREFERENCES, MODE_PRIVATE).edit()
                    .putString(PREFERENCE_ASSIGNED_TOPIC, assignedTopic)
                    .apply();
            mqttClient.subscribe(tallyTopic, 0, null, new IMqttActionListener() {
                @Override
                public void onSuccess(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken) {
                    updateNotification("Listening for tally on " + tallyTopic);
                }

                @Override
                public void onFailure(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken,
                        Throwable exception) {
                    Log.e(TAG, "Unable to subscribe to assigned tally topic", exception);
                    updateNotification("MQTT tally subscription failed");
                }
            });
        } catch (JSONException | MqttException exception) {
            Log.e(TAG, "Invalid MQTT registration response", exception);
            updateNotification("Invalid MQTT registration response");
        }
    }

    private void handleTallyState(String content) {
        String state;
        if (FORMAT_JSON.equals(messageFormat)) {
            try {
                state = new JSONObject(content).optString("state", "");
            } catch (JSONException exception) {
                Log.e(TAG, "Invalid JSON tally payload", exception);
                updateNotification("Invalid JSON tally message");
                return;
            }
        } else {
            state = content.trim();
        }

        boolean live = "live".equalsIgnoreCase(state.trim());
        setLive(live);
        updateNotification(live ? "Tally is live" : "Tally is not live");
    }

    private void setLive(boolean live) {
        handler.post(() -> {
            if (borderView != null) {
                borderView.setLive(live);
            }
        });
    }

    private void scheduleReconnect() {
        handler.removeCallbacks(reconnectRunnable);
        handler.postDelayed(reconnectRunnable, RECONNECT_DELAY_MS);
    }

    private void showBorder() {
        if (borderView != null) {
            return;
        }

        borderView = new BorderView(this);
        borderView.setThickness(thickness);
        borderView.setColor(color);

        int type = WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY;
        WindowManager.LayoutParams params = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.MATCH_PARENT,
                type,
                WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                        | WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN
                        | WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
                PixelFormat.TRANSLUCENT);
        params.gravity = Gravity.TOP | Gravity.START;
        params.alpha = 0.75f;
        params.setTitle("DJI Tally Border");
        windowManager.addView(borderView, params);
    }

    private Notification buildNotification(String status) {
        return new Notification.Builder(this, CHANNEL_ID)
                .setContentTitle("DJI Tally Border")
                .setContentText(status)
                .setSmallIcon(android.R.drawable.ic_menu_view)
                .setOngoing(true)
                .build();
    }

    private void updateNotification(String status) {
        handler.post(() -> {
            if (!stopping && notificationManager != null) {
                notificationManager.notify(NOTIFICATION_ID, buildNotification(status));
            }
        });
    }

    private void createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            NotificationChannel channel = new NotificationChannel(
                    CHANNEL_ID, "Tally border", NotificationManager.IMPORTANCE_LOW);
            notificationManager.createNotificationChannel(channel);
        }
    }

    @Override
    public void onDestroy() {
        stopping = true;
        handler.removeCallbacks(reconnectRunnable);

        MqttAsyncClient client = mqttClient;
        mqttClient = null;
        if (client != null) {
            disconnectAndClose(client);
        }

        if (borderView != null) {
            BorderView view = borderView;
            borderView = null;
            if (view.isAttachedToWindow()) {
                try {
                    windowManager.removeView(view);
                } catch (IllegalArgumentException exception) {
                    Log.w(TAG, "Overlay view was already detached during service stop", exception);
                }
            }
        }
        super.onDestroy();
    }

    private void disconnectAndClose(MqttAsyncClient client) {
        if (!client.isConnected()) {
            closeMqttClient(client);
            return;
        }

        try {
            client.disconnect(0, null, new IMqttActionListener() {
                @Override
                public void onSuccess(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken) {
                    closeMqttClient(client);
                }

                @Override
                public void onFailure(
                        org.eclipse.paho.client.mqttv3.IMqttToken asyncActionToken,
                        Throwable exception) {
                    Log.w(TAG, "MQTT disconnect failed while stopping service", exception);
                    closeMqttClient(client);
                }
            });
        } catch (MqttException exception) {
            Log.w(TAG, "Unable to disconnect MQTT client while stopping service", exception);
            closeMqttClient(client);
        }
    }

    private void closeMqttClient(MqttAsyncClient client) {
        try {
            client.close();
        } catch (MqttException exception) {
            Log.e(TAG, "Unable to close MQTT client", exception);
        }
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }

    private static class BorderView extends View {
        private final android.graphics.Paint paint = new android.graphics.Paint(
                android.graphics.Paint.ANTI_ALIAS_FLAG);
        private int thickness = 6;
        private boolean live;

        BorderView(Service service) {
            super(service);
            setLayerType(View.LAYER_TYPE_SOFTWARE, null);
            paint.setStyle(android.graphics.Paint.Style.FILL);
        }

        void setThickness(int px) {
            thickness = px;
            invalidate();
        }

        void setColor(int value) {
            paint.setColor(value);
            invalidate();
        }

        void setLive(boolean value) {
            live = value;
            invalidate();
        }

        @Override
        protected void onDraw(android.graphics.Canvas canvas) {
            super.onDraw(canvas);
            if (!live) {
                return;
            }

            float t = thickness;
            float w = getWidth();
            float h = getHeight();
            canvas.drawRect(0, 0, w, t, paint);
            canvas.drawRect(0, h - t, w, h, paint);
            canvas.drawRect(0, 0, t, h, paint);
            canvas.drawRect(w - t, 0, w, h, paint);
        }
    }
}
