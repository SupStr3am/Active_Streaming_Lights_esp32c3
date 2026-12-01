# DJI Tally Border

An Android app that displays a touch-through border on all four screen edges
when the MQTT tally state is `live`. It is intended for use over DJI Fly on the
DJI RC Pro 2.

## Build in VS Code

1. Install Android Studio once, or install Android SDK command-line tools and
   Android SDK Platform 35 + Build Tools.
2. Install JDK 17.
3. Open this folder in VS Code.
4. From the project directory run the checked-in Gradle wrapper:

   ```bash
   .\gradlew.bat assembleDebug
   ```

   The wrapper pins Gradle 8.9, which matches Android Gradle Plugin 8.7.3.

5. APK output:

   `app/build/outputs/apk/debug/app-debug.apk`

To build a release APK, run `.\gradlew.bat assembleRelease`. Without a release
signing configuration, the output at `app/build/outputs/apk/release/` is
unsigned and must be signed before installation.

The app intentionally targets API 30 for the Android 11 controller. The
Google Play `ExpiredTargetSdkVersion` lint check is disabled for this sideloaded
app; this does not make it eligible for Google Play distribution.

You can install it using ADB:

```bash
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

## On the DJI RC Pro 2

1. Install and launch the app.
2. Configure the MQTT broker address and port, registration topic, and optional
   credentials. The app registers using the controller's Android ID and
   subscribes to the tally topic returned by the registration server.
   The assigned topic (for example, `cam/1`) appears in the **Assigned device
   topic** field; publish tally messages to that topic.
3. Select the payload format. JSON (`{"state":"live"}`) matches the existing
   OBS script; plain text (`live`) is also supported.
4. Set the border thickness from 1 to 40 physical pixels and choose a color.
5. Tap **Start overlay**. Grant the "Display over other apps" permission if
   Android prompts, then return to the app and tap **Start overlay** again.
   The frame appears only when the received state is
   `live`; other states hide it. Tap **Stop overlay** to disconnect and remove it.

The app keeps the overlay and MQTT connection in a foreground service while
active, with a persistent notification. It automatically retries failed
connections and reconnects after an established connection is lost. The overlay
uses `FLAG_NOT_TOUCHABLE` and `FLAG_NOT_FOCUSABLE`.

## Important testing notes

- The border is drawn at the actual edges of the overlay window, using a fixed
  pixel thickness (not dp), so the slider is resolution-oriented.
- `FLAG_LAYOUT_NO_LIMITS` is used to request the full display area. Android/DJI
  may still apply display cutout or system-window behavior differently; verify
  the edge alignment on the controller.
- Android 11 does not have Android 12's overlay touch-blocking behavior, but
  test the actual controller. DJI's customized Android build may behave
  differently.
- The MQTT registration response must contain a `topic` field, as in the
  existing base-station service. The app expects the server to publish that
  response to `<registration-topic>/<Android-ID>`.
- The existing OBS publisher does not retain messages. On a new connection or
  reconnect, the border remains hidden until the publisher sends the next tally
  update; broker-side current-state synchronization is not provided.
- Broker credentials are stored in the app's private preferences on-device.
