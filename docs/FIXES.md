# Device corrections

## PoE channel labels

`files/etc/config/poe` uses the existing daemon channel IDs and reverses their physical labels within each bank of eight: channels 1–8 → ports 8–1, 9–16 → 16–9, 17–24 → 24–17. Budget is 180 W. This changes the reported mapping, not the MCU protocol or switching. Two powered outputs were corroborated on hardware; all 24 outputs were not independently load-tested. Check the mapping before any individual-port power operation.

## Automatic cooling

`post-install/fan-control.sh` identifies `gpio_fan` and `cpu_thermal` by name. It uses only the supported nonzero nominal 5000/8200 settings. These readings report the selected state, not independent tachometry.

CPU ≥60 °C, PoE ≥90 W, invalid/missing data or an alarm selects high. Low requires CPU ≤50 °C and PoE ≤60 W for three eligible observations. Sampling includes a five-second sleep plus query/processing time. The thresholds are conservative project policy, not manufacturer ratings. No PSU/PoE temperature sensor was available.

Startup, handled termination and normal service stop request high. Discovery failure requests high for every positively identified fan before refusing. `procd` has a finite five-retry budget; SIGKILL, a hung process/kernel or exhausted retries can leave the previous setting. This is not a hardware thermal safety guarantee. Full 180 W thermal qualification was not performed.

## Physical PoE indicators

`post-install/poe-led-control.sh` owns only LED entity 2, physical ports 1–24. It uses existing named files under `/sys/kernel/debug/rtl838x/led`, not `/dev/mem`, guessed GPIOs, an RTL8231 mux change or a new kernel driver. The exact model, port map and existing LED enable bits must match.

The per-port software word's bits 6–8 encode entity 2: field 5 is steady on and field 4 is 512 ms hardware blinking. Cached native PoE status maps delivering power → steady, known fault → blink, disabled/searching/requesting → off. Unknown or unavailable status clears the indication and records a health transition. It never changes power delivery.

Read/modify/write preserves other fields but is not atomic against another writer. Run only one LED writer. Normal stop clears the owned fields; SIGKILL/hangs can leave stale indicators. The mirror is an indication, not an electrical measurement or power interlock.

The exact-model physical route was confirmed by a bounded one-port test and operator observation. The persistent mirror then passed stop-clear/restart-on checks with existing powered outputs. Initial use of BusyBox `printf` returned failure despite applying the debugfs value; the current writer uses a fixed validated hexadecimal `echo` token and checks exact readback. No errno/root cause is claimed.

## Management root URL

The native HTTPS root already supplies a meta-refresh to `/cgi-bin/luci/`. `post-install/root-url.sh` adds only native uhttpd HTTP-to-HTTPS redirection on the same explicit management IPv4. It rejects wildcard, multiple, loopback and multicast binds. Set a root password privately before enabling LuCI; SSH remains key-only. The provisioning guard refuses missing helpers and repeated provisioning before overwriting configuration. No plaintext login is served.

## Reproducibility

The one-line `reproducible-7z.patch` normalizes the kernel archive input mtime. Make receives the pinned core epoch on its command line because an environment-only value can be overridden by package targets. Fresh APK outputs must be generated under that policy. A retained cache/signing key affects exact bytes; repeatability is scoped to the actual repeat described in release validation, not an independent clean-room rebuild.
