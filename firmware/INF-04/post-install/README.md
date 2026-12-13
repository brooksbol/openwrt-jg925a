# Runtime corrections

See [the public fix notes](../../../docs/FIXES.md) for exact behavior, limits and hardware evidence. Scripts are included in both image variants. The generic staging defaults start conservative fan control but disable network management, PoE, time sync and indicator activation until operator provisioning.

The tests use pure policy inputs or isolated fake filesystems; they do not access a switch:

```sh
python3 -m unittest discover -s firmware/INF-04/post-install -p 'test_*.py'
```

`poe-led-once.sh` is the separately bounded physical-mapping experiment, not the persistent service. It temporarily owns only physical port 17's entity-2 indicator and restores the owned field; do not run it concurrently with the mirror. No scripts in this directory authorize a production change.
