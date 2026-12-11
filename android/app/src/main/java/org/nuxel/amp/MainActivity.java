package org.nuxel.amp;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.database.Cursor;
import android.media.AudioAttributes;
import android.media.AudioFocusRequest;
import android.media.AudioManager;
import android.media.MediaPlayer;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

/**
 * Native Android companion for Nuxel Amp.
 *
 * The GTK4/GStreamer desktop engine cannot run on Android. This activity is a
 * deliberately dependency-free audio shell that imports local audio through the
 * Storage Access Framework and plays it with the platform MediaPlayer.
 */
public final class MainActivity extends Activity implements MediaPlayer.OnCompletionListener {
    private static final int REQUEST_AUDIO = 4102;

    private static final class Track {
        final Uri uri;
        final String name;

        Track(Uri uri, String name) {
            this.uri = uri;
            this.name = name;
        }
    }

    private final List<Track> tracks = new ArrayList<>();
    private final MediaPlayer player = new MediaPlayer();
    private AudioManager audioManager;
    private AudioFocusRequest focusRequest;
    private int currentIndex = -1;
    private boolean prepared;
    private boolean playing;

    private TextView titleView;
    private TextView statusView;
    private TextView emptyView;
    private LinearLayout libraryView;
    private Button playPauseButton;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        audioManager = (AudioManager) getSystemService(AUDIO_SERVICE);
        player.setAudioAttributes(new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                .build());
        player.setOnPreparedListener(mp -> {
            prepared = true;
            startPrepared();
        });
        player.setOnCompletionListener(this);
        player.setOnErrorListener((mp, what, extra) -> {
            prepared = false;
            playing = false;
            updateTransport();
            Toast.makeText(this, "This audio file could not be played.", Toast.LENGTH_SHORT).show();
            return true;
        });
        setContentView(buildInterface());
        bindFocusRequest();
        updateTransport();
    }

    private void bindFocusRequest() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            focusRequest = new AudioFocusRequest.Builder(AudioManager.AUDIOFOCUS_GAIN)
                    .setAudioAttributes(new AudioAttributes.Builder()
                            .setUsage(AudioAttributes.USAGE_MEDIA)
                            .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                            .build())
                    .setOnAudioFocusChangeListener(change -> {
                        if (change == AudioManager.AUDIOFOCUS_LOSS ||
                                change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
                            pause();
                        }
                    })
                    .build();
        }
    }

    private View buildInterface() {
        int pad = dp(24);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        root.setPadding(pad, dp(18), pad, pad);
        root.setBackgroundColor(getColor(R.color.amp_background));

        TextView logo = new TextView(this);
        logo.setText("◉");
        logo.setTextColor(getColor(R.color.amp_cyan));
        logo.setTextSize(TypedValue.COMPLEX_UNIT_SP, 72);
        logo.setGravity(Gravity.CENTER);
        root.addView(logo);

        TextView name = new TextView(this);
        name.setText("Nuxel Amp");
        name.setTextColor(getColor(R.color.amp_text));
        name.setTextSize(TypedValue.COMPLEX_UNIT_SP, 34);
        name.setGravity(Gravity.CENTER);
        root.addView(name);

        TextView subtitle = new TextView(this);
        subtitle.setText("Native Android local audio companion");
        subtitle.setTextColor(getColor(R.color.amp_cyan));
        subtitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        subtitle.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams subtitleParams = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        subtitleParams.setMargins(0, 0, 0, dp(18));
        root.addView(subtitle, subtitleParams);

        titleView = new TextView(this);
        titleView.setText("Import local audio to begin");
        titleView.setTextColor(getColor(R.color.amp_text));
        titleView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 19);
        titleView.setGravity(Gravity.CENTER);
        titleView.setSingleLine(true);
        root.addView(titleView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        statusView = new TextView(this);
        statusView.setText("Ready");
        statusView.setTextColor(getColor(R.color.amp_text_muted));
        statusView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        statusView.setGravity(Gravity.CENTER);
        root.addView(statusView);

        LinearLayout transport = new LinearLayout(this);
        transport.setOrientation(LinearLayout.HORIZONTAL);
        transport.setGravity(Gravity.CENTER);
        transport.setPadding(0, dp(14), 0, dp(14));
        Button previous = transportButton("◀◀");
        previous.setContentDescription("Previous track");
        previous.setOnClickListener(v -> previous());
        playPauseButton = transportButton("▶");
        playPauseButton.setContentDescription("Play or pause");
        playPauseButton.setTextSize(TypedValue.COMPLEX_UNIT_SP, 30);
        playPauseButton.setOnClickListener(v -> togglePlayPause());
        Button next = transportButton("▶▶");
        next.setContentDescription("Next track");
        next.setOnClickListener(v -> next());
        transport.addView(previous);
        transport.addView(playPauseButton);
        transport.addView(next);
        root.addView(transport);

        Button importButton = new Button(this);
        importButton.setText("Import Audio");
        importButton.setAllCaps(false);
        importButton.setTextColor(getColor(R.color.amp_background));
        importButton.setBackgroundTintList(ColorStateList.valueOf(getColor(R.color.amp_cyan)));
        importButton.setOnClickListener(v -> openPicker());
        root.addView(importButton, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        emptyView = new TextView(this);
        emptyView.setText("Files you import stay on this device. No network permission is requested.");
        emptyView.setTextColor(getColor(R.color.amp_text_muted));
        emptyView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12);
        emptyView.setGravity(Gravity.CENTER);
        emptyView.setPadding(0, dp(16), 0, dp(8));
        root.addView(emptyView);

        ScrollView scroll = new ScrollView(this);
        libraryView = new LinearLayout(this);
        libraryView.setOrientation(LinearLayout.VERTICAL);
        scroll.addView(libraryView);
        root.addView(scroll, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f));

        return root;
    }

    private Button transportButton(String label) {
        Button button = new Button(this);
        button.setText(label);
        button.setAllCaps(false);
        button.setTextColor(getColor(R.color.amp_cyan));
        button.setBackgroundColor(getColor(R.color.amp_surface));
        LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(dp(72), dp(64));
        params.setMargins(dp(6), 0, dp(6), 0);
        button.setLayoutParams(params);
        return button;
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private void openPicker() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType("audio/*");
        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION |
                Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        startActivityForResult(intent, REQUEST_AUDIO);
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != REQUEST_AUDIO || resultCode != RESULT_OK || data == null) {
            return;
        }
        List<Uri> selected = new ArrayList<>();
        if (data.getClipData() != null) {
            for (int i = 0; i < data.getClipData().getItemCount(); i++) {
                selected.add(data.getClipData().getItemAt(i).getUri());
            }
        } else if (data.getData() != null) {
            selected.add(data.getData());
        }
        int added = 0;
        for (Uri uri : selected) {
            try {
                getContentResolver().takePersistableUriPermission(
                        uri, Intent.FLAG_GRANT_READ_URI_PERMISSION);
            } catch (SecurityException ignored) {
                // Some providers grant only a temporary read permission.
            }
            tracks.add(new Track(uri, displayName(uri)));
            added++;
        }
        if (added > 0) {
            refreshLibrary();
            if (currentIndex < 0) {
                select(0, false);
            }
            Toast.makeText(this, added + (added == 1 ? " track imported" : " tracks imported"),
                    Toast.LENGTH_SHORT).show();
        }
    }

    private String displayName(Uri uri) {
        ContentResolver resolver = getContentResolver();
        try (Cursor cursor = resolver.query(uri, new String[]{OpenableColumns.DISPLAY_NAME},
                null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (index >= 0) {
                    String value = cursor.getString(index);
                    if (value != null && !value.isEmpty()) {
                        return value;
                    }
                }
            }
        } catch (RuntimeException ignored) {
            // Fall through to the URI segment.
        }
        String fallback = uri.getLastPathSegment();
        return fallback == null || fallback.isEmpty() ? "Audio track" : fallback;
    }

    private void refreshLibrary() {
        libraryView.removeAllViews();
        emptyView.setVisibility(tracks.isEmpty() ? View.VISIBLE : View.GONE);
        for (int i = 0; i < tracks.size(); i++) {
            final int index = i;
            TextView row = new TextView(this);
            row.setText((i == currentIndex ? "▶  " : "•  ") + tracks.get(i).name);
            row.setTextColor(getColor(i == currentIndex ? R.color.amp_cyan : R.color.amp_text));
            row.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
            row.setPadding(dp(8), dp(12), dp(8), dp(12));
            row.setOnClickListener(v -> select(index, true));
            row.setBackgroundColor(getColor(R.color.amp_surface));
            LinearLayout.LayoutParams params = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            params.setMargins(0, dp(3), 0, dp(3));
            libraryView.addView(row, params);
        }
    }

    private void select(int index, boolean autoPlay) {
        if (index < 0 || index >= tracks.size()) {
            return;
        }
        currentIndex = index;
        prepared = false;
        playing = false;
        player.reset();
        player.setAudioAttributes(new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                .build());
        try {
            player.setDataSource(this, tracks.get(index).uri);
            player.prepareAsync();
        } catch (IOException | RuntimeException error) {
            prepared = false;
            playing = false;
            Toast.makeText(this, "Could not open " + tracks.get(index).name,
                    Toast.LENGTH_SHORT).show();
        }
        titleView.setText(tracks.get(index).name);
        statusView.setText(autoPlay || playing ? "Loading…" : "Ready");
        refreshLibrary();
        updateTransport();
    }

    private void startPrepared() {
        if (!requestAudioFocus()) {
            statusView.setText("Paused — audio focus denied");
            return;
        }
        player.start();
        playing = true;
        statusView.setText("Playing");
        updateTransport();
    }

    private boolean requestAudioFocus() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && focusRequest != null) {
            return audioManager.requestAudioFocus(focusRequest) ==
                    AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
        }
        return audioManager.requestAudioFocus(
                change -> {
                    if (change == AudioManager.AUDIOFOCUS_LOSS ||
                            change == AudioManager.AUDIOFOCUS_LOSS_TRANSIENT) {
                        pause();
                    }
                }, AudioManager.STREAM_MUSIC, AudioManager.AUDIOFOCUS_GAIN) ==
                AudioManager.AUDIOFOCUS_REQUEST_GRANTED;
    }

    private void abandonAudioFocus() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && focusRequest != null) {
            audioManager.abandonAudioFocusRequest(focusRequest);
        } else {
            audioManager.abandonAudioFocus(null);
        }
    }

    private void togglePlayPause() {
        if (playing) {
            pause();
        } else if (prepared && currentIndex >= 0) {
            startPrepared();
        } else if (!tracks.isEmpty()) {
            select(currentIndex < 0 ? 0 : currentIndex, true);
        }
    }

    private void pause() {
        if (player.isPlaying()) {
            player.pause();
        }
        playing = false;
        statusView.setText("Paused");
        updateTransport();
    }

    private void next() {
        if (tracks.isEmpty()) {
            return;
        }
        select((currentIndex + 1) % tracks.size(), true);
    }

    private void previous() {
        if (tracks.isEmpty()) {
            return;
        }
        select((currentIndex - 1 + tracks.size()) % tracks.size(), true);
    }

    private void updateTransport() {
        playPauseButton.setText(playing ? "❚❚" : "▶");
        playPauseButton.setContentDescription(playing ? "Pause" : "Play");
    }

    @Override
    public void onCompletion(MediaPlayer mp) {
        next();
    }

    @Override
    protected void onDestroy() {
        abandonAudioFocus();
        player.release();
        super.onDestroy();
    }
}
