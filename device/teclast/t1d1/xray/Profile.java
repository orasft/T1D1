package org.teclast.t1d1.xray;

import java.net.URI;
import java.util.Base64;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

/** Only accept a single Reality exit. Never import routes, listeners or direct fallbacks. */
final class Profile {
    private static final Set<String> FIELDS = Set.of(
            "security", "type", "encryption", "flow", "pbk", "sid", "fp", "sni", "headerType");

    private static void require(boolean valid) {
        if (!valid) throw new IllegalArgumentException();
    }

    static String config(String link, int fd) {
        require(link.length() <= 4096 && fd >= 0);
        URI uri = URI.create(link);
        String ip = uri.getHost();
        String id = uri.getRawUserInfo();
        int port = uri.getPort();
        require("vless".equals(uri.getScheme()) && ip != null && id != null
                && port > 0 && port <= 65535 && uri.getRawQuery() != null
                && ("".equals(uri.getPath()) || "/".equals(uri.getPath())));
        // A numeric endpoint needs no DNS before the tunnel exists.
        require(ip.matches("[0-9]{1,3}(\\.[0-9]{1,3}){3}"));
        for (String part : ip.split("\\.")) {
            require((part.length() == 1 || !part.startsWith("0")) && Integer.parseInt(part) < 256);
        }
        require(id.matches("(?i)[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}"));
        Map<String, String> q = new HashMap<>();
        for (String field : uri.getRawQuery().split("&", -1)) {
            String[] pair = field.split("=", 2);
            require(pair.length == 2 && FIELDS.contains(pair[0]) && q.put(pair[0], pair[1]) == null);
        }
        require("reality".equals(q.get("security"))
                && Set.of("tcp", "raw").contains(q.getOrDefault("type", "tcp"))
                && "none".equals(q.getOrDefault("headerType", "none"))
                && "none".equals(q.getOrDefault("encryption", "none")));
        String flow = q.getOrDefault("flow", "");
        String fp = q.getOrDefault("fp", "chrome");
        String sni = q.getOrDefault("sni", "");
        String pbk = q.getOrDefault("pbk", "");
        String sid = q.getOrDefault("sid", "");
        require(flow.isEmpty() || flow.equals("xtls-rprx-vision"));
        require(Set.of("chrome", "firefox", "safari", "ios", "edge").contains(fp));
        require(sni.length() <= 253 && sni.matches("(?i)[a-z0-9.-]+"));
        for (String label : sni.split("\\.", -1)) {
            require(label.matches("(?i)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?"));
        }
        require(sid.matches("(?i)([a-f0-9]{2}){0,8}"));
        require(pbk.matches("[A-Za-z0-9_-]{43}") && Base64.getUrlDecoder().decode(pbk).length == 32);
        // Every interpolated value is an integer or restricted to a JSON-safe alphabet.
        return String.format(java.util.Locale.ROOT, """
                {"env":{"xray.tun.fd":"%d"},"log":{"loglevel":"none"},
                 "inbounds":[{"protocol":"tun","settings":{"name":"xray0","mtu":1280}}],
                 "outbounds":[{"protocol":"vless",
                   "settings":{"address":"%s","port":%d,
                     "id":"%s","encryption":"none","flow":"%s"},
                   "streamSettings":{"network":"tcp","security":"reality",
                     "realitySettings":{"serverName":"%s","fingerprint":"%s",
                       "publicKey":"%s","shortId":"%s"}}}]}
                """, fd, ip, port, id, flow, sni, fp, pbk, sid);
    }
}
