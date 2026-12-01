package at.kaindorfgames.djitally;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Spinner;
import android.widget.TextView;
import android.widget.Toast;

public class MainActivity extends Activity {
    private static final int REQUEST_OVERLAY = 1001;
    private static final String PREFERENCES = "tally_settings";
    private static final String PREFERENCE_ASSIGNED_TOPIC = "assigned_topic";
    private static final String FORMAT_JSON = "json";
    private static final String FORMAT_TEXT = "text";
    private static final String[] COLOR_NAMES = {"Red", "Green", "Blue", "Amber", "White"};
    private static final int[] COLORS = {
            Color.RED, Color.GREEN, Color.BLUE, Color.rgb(255, 191, 0), Color.WHITE
    };

    private SharedPreferences preferences;
    private EditText brokerInput;
    private EditText portInput;
    private EditText topicInput;
    private EditText assignedTopicInput;
    private EditText usernameInput;
    private EditText passwordInput;
    private Spinner formatSpinner;
    private Spinner colorSpinner;
    private SeekBar thicknessBar;
    private TextView thicknessLabel;
    private Button toggleButton;
    private boolean borderEnabled;
    private final SharedPreferences.OnSharedPreferenceChangeListener preferenceListener =
            (sharedPreferences, key) -> {
                if (PREFERENCE_ASSIGNED_TOPIC.equals(key)) {
                    runOnUiThread(this::refreshAssignedTopic);
                }
            };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        preferences = getSharedPreferences(PREFERENCES, MODE_PRIVATE);
        int savedThickness = preferences.contains("thickness")
                ? preferences.getInt("thickness", 6)
                : getPreferences(0).getInt("thickness", 6);

        ScrollView scrollView = new ScrollView(this);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(24), dp(24), dp(24), dp(24));
        root.setBackgroundColor(Color.rgb(245, 245, 245));
        scrollView.addView(root);

        TextView title = new TextView(this);
        title.setText("DJI Tally Border");
        title.setTextSize(24);
        title.setTextColor(Color.BLACK);
        root.addView(title, matchWrap());

        TextView description = new TextView(this);
        description.setText("Connect to your MQTT tally server. The border is shown only while the received state is live.");
        description.setTextSize(16);
        description.setTextColor(Color.DKGRAY);
        description.setPadding(0, dp(8), 0, dp(16));
        root.addView(description, matchWrap());

        addLabel(root, "MQTT broker address");
        brokerInput = addInput(root, preferences.getString("broker", ""), "Hostname or IP address");

        addLabel(root, "MQTT port");
        portInput = addInput(root, preferences.getString("port", "1883"), "1883");
        portInput.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);

        addLabel(root, "MQTT registration topic");
        topicInput = addInput(root, preferences.getString("topic", "register"), "register");

        addLabel(root, "Assigned device topic");
        assignedTopicInput = addInput(root,
                preferences.getString(PREFERENCE_ASSIGNED_TOPIC, ""),
                "Assigned after MQTT registration");
        assignedTopicInput.setKeyListener(null);
        assignedTopicInput.setTextIsSelectable(true);

        addLabel(root, "Username (optional)");
        usernameInput = addInput(root, preferences.getString("username", ""), "Username");

        addLabel(root, "Password (optional)");
        passwordInput = addInput(root, preferences.getString("password", ""), "Password");
        passwordInput.setInputType(android.text.InputType.TYPE_CLASS_TEXT
                | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);

        addLabel(root, "Tally message format");
        formatSpinner = addSpinner(root, new String[]{
                "JSON: {\"state\":\"live\"} (existing system)",
                "Plain text: live"
        });
        formatSpinner.setSelection(FORMAT_TEXT.equals(
                preferences.getString("format", FORMAT_JSON)) ? 1 : 0);

        addLabel(root, "Border thickness");
        thicknessLabel = new TextView(this);
        thicknessLabel.setTextColor(Color.BLACK);
        thicknessLabel.setTextSize(16);
        root.addView(thicknessLabel, matchWrap());

        thicknessBar = new SeekBar(this);
        thicknessBar.setMax(39);
        thicknessBar.setProgress(Math.max(1,
                Math.min(40, savedThickness)) - 1);
        thicknessBar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override
            public void onProgressChanged(SeekBar seekBar, int progress, boolean fromUser) {
                int px = progress + 1;
                updateThicknessLabel(px);
                preferences.edit().putInt("thickness", px).apply();
                if (borderEnabled) {
                    Intent intent = new Intent(MainActivity.this, BorderService.class);
                    intent.setAction(BorderService.ACTION_UPDATE);
                    intent.putExtra(BorderService.EXTRA_THICKNESS, px);
                    startService(intent);
                }
            }

            @Override public void onStartTrackingTouch(SeekBar seekBar) {}
            @Override public void onStopTrackingTouch(SeekBar seekBar) {}
        });
        root.addView(thicknessBar, matchWrap());
        updateThicknessLabel(thicknessBar.getProgress() + 1);

        addLabel(root, "Border color");
        colorSpinner = addSpinner(root, COLOR_NAMES);
        colorSpinner.setSelection(Math.max(0,
                Math.min(COLORS.length - 1, preferences.getInt("color_index", 0))));
        colorSpinner.setOnItemSelectedListener(new android.widget.AdapterView.OnItemSelectedListener() {
            @Override
            public void onItemSelected(android.widget.AdapterView<?> parent, View view,
                                       int position, long id) {
                preferences.edit().putInt("color_index", position).apply();
                if (borderEnabled) {
                    Intent intent = new Intent(MainActivity.this, BorderService.class);
                    intent.setAction(BorderService.ACTION_UPDATE);
                    intent.putExtra(BorderService.EXTRA_COLOR, COLORS[position]);
                    startService(intent);
                }
            }

            @Override public void onNothingSelected(android.widget.AdapterView<?> parent) {}
        });

        TextView topicNote = new TextView(this);
        topicNote.setText("The server assigns the tally topic after registration. Your device ID is registered automatically.");
        topicNote.setTextColor(Color.DKGRAY);
        topicNote.setPadding(0, dp(8), 0, dp(16));
        root.addView(topicNote, matchWrap());

        toggleButton = new Button(this);
        toggleButton.setOnClickListener(v -> toggleBorder());
        root.addView(toggleButton, matchWrap());

        setContentView(scrollView);
        refreshButton();
    }

    private void toggleBorder() {
        if (borderEnabled) {
            stopService(new Intent(this, BorderService.class));
            borderEnabled = false;
            refreshButton();
            return;
        }

        if (!Settings.canDrawOverlays(this)) {
            Intent permissionIntent = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                    Uri.parse("package:" + getPackageName()));
            startActivityForResult(permissionIntent, REQUEST_OVERLAY);
            return;
        }

        if (!saveAndValidateSettings()) {
            return;
        }

        preferences.edit().remove(PREFERENCE_ASSIGNED_TOPIC).apply();
        refreshAssignedTopic();

        Intent intent = new Intent(this, BorderService.class);
        intent.setAction(BorderService.ACTION_START);
        intent.putExtra(BorderService.EXTRA_THICKNESS, thicknessBar.getProgress() + 1);
        intent.putExtra(BorderService.EXTRA_COLOR,
                COLORS[colorSpinner.getSelectedItemPosition()]);
        intent.putExtra(BorderService.EXTRA_BROKER, brokerInput.getText().toString().trim());
        intent.putExtra(BorderService.EXTRA_PORT,
                Integer.parseInt(portInput.getText().toString().trim()));
        intent.putExtra(BorderService.EXTRA_TOPIC, topicInput.getText().toString().trim());
        intent.putExtra(BorderService.EXTRA_USERNAME, usernameInput.getText().toString().trim());
        intent.putExtra(BorderService.EXTRA_PASSWORD, passwordInput.getText().toString());
        intent.putExtra(BorderService.EXTRA_MESSAGE_FORMAT,
                formatSpinner.getSelectedItemPosition() == 0 ? FORMAT_JSON : FORMAT_TEXT);
        startForegroundService(intent);
        borderEnabled = true;
        refreshButton();
    }

    private boolean saveAndValidateSettings() {
        String broker = brokerInput.getText().toString().trim();
        String portText = portInput.getText().toString().trim();
        String topic = topicInput.getText().toString().trim();

        if (broker.isEmpty()) {
            showError("Enter an MQTT broker address.");
            return false;
        }
        if (topic.isEmpty() || topic.contains("#") || topic.contains("+")) {
            showError("Enter a valid registration topic without MQTT wildcards.");
            return false;
        }

        int port;
        try {
            port = Integer.parseInt(portText);
        } catch (NumberFormatException exception) {
            showError("Enter a valid MQTT port from 1 to 65535.");
            return false;
        }
        if (port < 1 || port > 65535) {
            showError("Enter a valid MQTT port from 1 to 65535.");
            return false;
        }

        preferences.edit()
                .putString("broker", broker)
                .putString("port", Integer.toString(port))
                .putString("topic", topic)
                .putString("username", usernameInput.getText().toString().trim())
                .putString("password", passwordInput.getText().toString())
                .putString("format", formatSpinner.getSelectedItemPosition() == 0
                        ? FORMAT_JSON : FORMAT_TEXT)
                .putInt("color_index", colorSpinner.getSelectedItemPosition())
                .apply();
        return true;
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == REQUEST_OVERLAY && Settings.canDrawOverlays(this)) {
            toggleBorder();
        }
    }

    @Override
    protected void onStart() {
        super.onStart();
        preferences.registerOnSharedPreferenceChangeListener(preferenceListener);
        refreshAssignedTopic();
    }

    @Override
    protected void onStop() {
        preferences.unregisterOnSharedPreferenceChangeListener(preferenceListener);
        super.onStop();
    }

    private void refreshButton() {
        toggleButton.setText(borderEnabled ? "Stop overlay" : "Start overlay");
    }

    private void updateThicknessLabel(int px) {
        thicknessLabel.setText("Thickness: " + px + " px");
    }

    private void refreshAssignedTopic() {
        if (assignedTopicInput != null) {
            assignedTopicInput.setText(
                    preferences.getString(PREFERENCE_ASSIGNED_TOPIC, ""));
        }
    }

    private void addLabel(LinearLayout parent, String text) {
        TextView label = new TextView(this);
        label.setText(text);
        label.setTextColor(Color.BLACK);
        label.setTextSize(16);
        label.setPadding(0, dp(12), 0, dp(4));
        parent.addView(label, matchWrap());
    }

    private EditText addInput(LinearLayout parent, String value, String hint) {
        EditText input = new EditText(this);
        input.setSingleLine(true);
        input.setText(value);
        input.setHint(hint);
        parent.addView(input, matchWrap());
        return input;
    }

    private Spinner addSpinner(LinearLayout parent, String[] choices) {
        Spinner spinner = new Spinner(this);
        ArrayAdapter<String> adapter = new ArrayAdapter<>(this,
                android.R.layout.simple_spinner_item, choices);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        spinner.setAdapter(adapter);
        parent.addView(spinner, matchWrap());
        return spinner;
    }

    private void showError(String message) {
        Toast.makeText(this, message, Toast.LENGTH_LONG).show();
    }

    private int dp(int value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private LinearLayout.LayoutParams matchWrap() {
        return new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT);
    }
}
