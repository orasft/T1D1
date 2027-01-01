package org.teclast.t1d1.xray;

import android.app.*;
import android.content.*;
import android.net.*;
import android.os.*;
import android.service.quicksettings.TileService;
import java.io.IOException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import libXray.LibXray;
import org.json.JSONObject;

public final class Tunnel extends VpnService {
    static final String STOP = "org.teclast.t1d1.xray.STOP";
    static final String REFRESH = "org.teclast.t1d1.xray.REFRESH";
    private static final ExecutorService worker = Executors.newSingleThreadExecutor();
    private static volatile Tunnel running;
    private static volatile String status = "Туннель выключен";
    private static boolean registered;
    private ParcelFileDescriptor tun;
    private volatile boolean revoked;

    static SharedPreferences profiles(Context c) {
        return c.getSharedPreferences("profiles", MODE_PRIVATE);
    }

    static boolean active() { return running != null; }

    private static volatile boolean validated;
    private static volatile boolean ready;
    private Network watched;
    private final ConnectivityManager.NetworkCallback monitor = new ConnectivityManager.NetworkCallback() {
        @Override public void onCapabilitiesChanged(Network net, NetworkCapabilities caps) {
            if (running != Tunnel.this || caps.getOwnerUid() != android.os.Process.myUid()) return;
            watched = net;
            validated = caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_VALIDATED);
            refresh();
        }

        @Override public void onLost(Network net) {
            if (running == Tunnel.this && net.equals(watched)) {
                validated = false;
                refresh();
            }
        }
    };
    private boolean listening;

    static boolean connected() { return active() && ready && validated; }

    static String state() {
        if (!active() || !ready) return status;
        return connected() ? "Туннель включён · сеть проверена Android"
                : "Туннель включён · доступ в интернет не подтверждён";
    }

    static PendingIntent settings(Context c) {
        return PendingIntent.getActivity(c, 0, new Intent(c, Profiles.class),
                PendingIntent.FLAG_IMMUTABLE);
    }

    static void toggle(Context c) {
        Intent cmd = new Intent(c, Tunnel.class);
        if (active()) cmd.setAction(STOP);
        c.startForegroundService(cmd);
    }

    private void update(String message) {
        status = message;
        refresh();
    }

    private void refresh() {
        sendBroadcast(new Intent(REFRESH).setPackage(getPackageName()));
        TileService.requestListeningState(this, new ComponentName(this, SwitchTile.class));
    }

    private static boolean invoke(String method, String config) throws Exception {
        JSONObject payload = new JSONObject();
        if (config != null) payload.put("xrayJson", config);
        JSONObject request = new JSONObject().put("apiVersion", 3)
                .put("method", method).put("payload", payload);
        return new JSONObject(LibXray.invoke(request.toString())).getBoolean("success");
    }

    @Override public int onStartCommand(Intent intent, int flags, int id) {
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("vpn", "Xray", NotificationManager.IMPORTANCE_LOW));
        startForeground(1, new Notification.Builder(this, "vpn")
                .setSmallIcon(android.R.drawable.ic_lock_lock).setContentTitle("Xray")
                .setContentIntent(settings(this)).setOngoing(true).build());
        boolean stop = intent != null && STOP.equals(intent.getAction());
        worker.execute(() -> {
            if (revoked || stop) {
                closeTunnel();
                update("Туннель выключен");
                stopSelf(id);
                return;
            }
            if (running == this) return;
            String error = "Не удалось открыть туннель";
            try {
                String link = profiles(this).getString("selected", "");
                if (link.isEmpty()) {
                    error = "Добавьте профиль";
                } else if (VpnService.prepare(this) != null) {
                    error = "Выберите Xray в настройках постоянной VPN";
                } else {
                    update("Подключение…");
                    Profile.config(link, 0);
                    tun = new Builder().setSession("Xray").setMtu(1280)
                            .setConfigureIntent(settings(this))
                            .addAddress("10.77.0.1", 32).addAddress("fd77::1", 128)
                            .addRoute("0.0.0.0", 0).addRoute("::", 0)
                            .addDnsServer("9.9.9.9").establish();
                    // Android only identifies the active owner after establish().
                    if (tun != null && isAlwaysOn() && isLockdownEnabled() && !revoked) {
                        if (!registered) {
                            LibXray.registerDialerController(fd -> {
                                Tunnel t = running;
                                return t != null && !t.revoked && t.protect(Math.toIntExact(fd));
                            });
                            registered = true;
                        }
                        running = this;
                        if (invoke("runXray", Profile.config(link, tun.getFd())) && !revoked) {
                            getSystemService(ConnectivityManager.class).registerNetworkCallback(
                                    new NetworkRequest.Builder()
                                            .removeCapability(NetworkCapabilities.NET_CAPABILITY_NOT_VPN)
                                            .addTransportType(NetworkCapabilities.TRANSPORT_VPN)
                                            .build(), monitor);
                            listening = true;
                            ready = true;
                            update("Туннель включён");
                            return;
                        }
                    } else {
                        error = "Проверьте постоянную VPN и блокировку без VPN";
                    }
                }
            } catch (Exception | LinkageError ignored) {
                // Error messages can contain the endpoint and credentials.
            }
            closeTunnel();
            update(error);
            stopSelf(id);
        });
        return START_STICKY;
    }

    private void closeTunnel() {
        if (running == this) {
            running = null;
            ready = false;
            validated = false;
            if (listening) {
                getSystemService(ConnectivityManager.class).unregisterNetworkCallback(monitor);
                listening = false;
            }
            try { invoke("stopXray", null); } catch (Exception | LinkageError ignored) {}
        }
        if (tun != null) {
            try { tun.close(); } catch (IOException ignored) {}
            tun = null;
        }
    }

    @Override public void onRevoke() {
        revoked = true;
        stopSelf();
    }

    @Override public void onDestroy() {
        revoked = true;
        worker.execute(() -> {
            if (running == this) {
                closeTunnel();
                update("Туннель выключен");
            }
        });
        super.onDestroy();
    }
}
