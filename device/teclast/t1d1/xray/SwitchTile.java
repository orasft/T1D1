package org.teclast.t1d1.xray;

import android.net.VpnService;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;

public final class SwitchTile extends TileService {
    @Override public void onStartListening() {
        Tile tile = getQsTile();
        if (tile == null) return;
        tile.setLabel("Xray");
        tile.setSubtitle(Tunnel.state());
        tile.setState(Tunnel.connected() ? Tile.STATE_ACTIVE : Tile.STATE_INACTIVE);
        tile.updateTile();
    }

    @Override public void onClick() {
        if (isLocked()) unlockAndRun(this::toggle);
        else toggle();
    }

    private void toggle() {
        if (!Tunnel.active() && (Tunnel.profiles(this).getString("selected", "").isEmpty()
                || VpnService.prepare(this) != null)) {
            startActivityAndCollapse(Tunnel.settings(this));
        } else {
            Tunnel.toggle(this);
        }
    }
}
