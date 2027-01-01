package org.teclast.t1d1.xray;

import android.app.Activity;
import android.content.*;
import android.net.VpnService;
import android.os.Bundle;
import android.provider.Settings;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import java.util.ArrayList;
import java.util.List;

public final class Profiles extends Activity {
    private final List<String> links = new ArrayList<>();
    private TextView status;
    private Button toggle;
    private LinearLayout choices;
    private EditText input;

    private final BroadcastReceiver receiver = new BroadcastReceiver() {
        @Override public void onReceive(Context c, Intent i) { render(); }
    };

    private Button button(LinearLayout parent, String label, Runnable action) {
        Button b = new Button(this);
        b.setText(label);
        b.setOnClickListener(v -> action.run());
        parent.addView(b);
        return b;
    }

    private LinearLayout column() {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        return l;
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        ScrollView scroll = new ScrollView(this);
        LinearLayout body = column();
        int pad = Math.round(getResources().getDisplayMetrics().density * 20);
        body.setPadding(pad, pad, pad, pad);
        scroll.addView(body);
        status = new TextView(this);
        body.addView(status);
        toggle = button(body, "", () -> {
            if (!Tunnel.active() && VpnService.prepare(this) != null) {
                startActivity(new Intent(Settings.ACTION_VPN_SETTINGS));
            } else {
                Tunnel.toggle(this);
            }
        });
        choices = column();
        body.addView(choices);
        input = new EditText(this);
        input.setHint("vless:// · REALITY · TCP");
        input.setSingleLine();
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        input.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        input.setSaveEnabled(false);
        body.addView(input);
        button(body, "Добавить профиль", () -> {
            String link = input.getText().toString().trim();
            input.setText("");
            try { Profile.config(link, 0); }
            catch (RuntimeException invalid) {
                input.setError("Нужна ссылка VLESS с IPv4, REALITY и TCP");
                return;
            }
            if (!links.contains(link)) links.add(link);
            persist(Tunnel.active() ? selected() : link);
        });
        button(body, "Настройки VPN", () -> startActivity(new Intent(Settings.ACTION_VPN_SETTINGS)));
        setContentView(scroll);
    }

    private String selected() { return Tunnel.profiles(this).getString("selected", ""); }

    private void persist(String link) {
        Tunnel.profiles(this).edit().putString("selected", link)
                .putString("links", String.join("\n", links)).apply();
        render();
    }

    private void render() {
        boolean on = Tunnel.active();
        String selected = selected();
        status.setText(Tunnel.state());
        toggle.setText(on ? "Отключить туннель" : "Подключить");
        toggle.setEnabled(on || !selected.isEmpty());
        choices.removeAllViews();
        for (String link : links) {
            String label = "Профиль " + (links.indexOf(link) + 1);
            button(choices, (link.equals(selected) ? "✓ " : "") + label,
                    () -> persist(link)).setEnabled(!on);
        }
        if (!selected.isEmpty()) {
            button(choices, "Удалить выбранный профиль", () -> {
                links.remove(selected);
                persist(links.isEmpty() ? "" : links.get(0));
            }).setEnabled(!on);
        }
    }

    @Override protected void onStart() {
        super.onStart();
        registerReceiver(receiver, new IntentFilter(Tunnel.REFRESH), RECEIVER_NOT_EXPORTED);
        links.clear();
        for (String link : Tunnel.profiles(this).getString("links", "").split("\n")) {
            if (!link.isEmpty()) links.add(link);
        }
        render();
    }

    @Override protected void onStop() {
        unregisterReceiver(receiver);
        input.setText("");
        super.onStop();
    }
}
