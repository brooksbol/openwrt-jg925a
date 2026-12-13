#!/usr/bin/env python3
"""Read protected offline UCI files; emit only semantic booleans, never values.

This checks this profile's explicit static configuration, not daemon/netifd runtime.
Native UCI grammar/content checks and physical isolation remain separate requirements.
"""
import argparse
import ipaddress
import json
from pathlib import Path
import shlex


def parse(path):
    sections = []
    for line in path.read_text().splitlines():
        row = shlex.split(line, comments=True)
        if not row:
            continue
        if row[0] == 'config' and len(row) in (2, 3):
            sections.append({'type': row[1], 'name': row[2] if len(row) == 3 else None, 'options': {}})
        elif row[0] in ('option', 'list') and len(row) == 3 and sections:
            values = sections[-1]['options'].setdefault(row[1], [])
            if row[0] == 'option' and values:
                raise ValueError('Duplicate option')
            values.append(row[2])
        else:
            raise ValueError('Unsupported UCI text form')
    return sections


def values(section, key):
    return section['options'].get(key, [])


def one(section, key):
    v = values(section, key)
    return v[0] if len(v) == 1 else None


def checks(network, dropbear, web):
    interfaces = [s for s in network if s['type'] == 'interface']
    external = [s for s in interfaces if s['name'] != 'loopback']
    management = external[0] if len(external) == 1 else None
    bridges = [s for s in network if s['type'] == 'device' and one(s, 'type') == 'bridge']
    vlans = [s for s in network if s['type'] == 'bridge-vlan']
    addressed = [s for s in vlans if one(s, 'local') == '1']
    servers = [s for s in dropbear if s['type'] == 'dropbear']
    http = [s for s in web if s['type'] == 'uhttpd']
    m = management or {'options': {}, 'name': None}
    address = one(m, 'ipaddr')
    try:
        ip = ipaddress.IPv4Address(address)
        valid_ip = not (ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_link_local)
        ipaddress.IPv4Network(address + '/' + one(m, 'netmask'), strict=False)
    except (ValueError, TypeError):
        valid_ip = False
    bridge = bridges[0] if len(bridges) == 1 else {'options': {}}
    v = addressed[0] if len(addressed) == 1 else {'options': {}}
    d = servers[0] if len(servers) == 1 else {'options': {}}
    w = http[0] if len(http) == 1 else {'options': {}}
    return {
        'exactly_one_nonloopback_static_management_interface': len(external) == 1 and one(m, 'proto') == 'static' and valid_ip,
        'management_device_matches_only_local_bridge_vlan': len(bridges) == 1 and len(addressed) == 1 and one(v, 'device') == one(bridge, 'name') and one(m, 'device') == str(one(bridge, 'name')) + '.' + str(one(v, 'vlan')) and all(one(s, 'local') in ('0', '1') for s in vlans),
        'nonmanagement_vlans_have_no_local_termination': len(addressed) == 1 and all(one(s, 'local') == '0' for s in vlans if s is not v),
        'no_configured_routes_gateway_or_dns': not any(s['type'] in ('route', 'route6', 'rule', 'rule6') or any(k in s['options'] for k in ('gateway', 'ip6gw', 'dns')) for s in network),
        'no_configured_global_or_ula_ipv6_assignment': not any(any(k in s['options'] for k in ('ip6addr', 'ip6prefix', 'ula_prefix')) or one(s, 'ip6assign') not in (None, '0') or one(s, 'proto') == 'dhcpv6' for s in network) and one(m, 'delegate') == '0',
        'rstp_enabled_on_vlan_filtering_bridge': len(bridges) == 1 and one(bridge, 'vlan_filtering') == '1' and one(bridge, 'stp') == '1' and one(bridge, 'stp_proto') == 'rstp',
        'dropbear_single_staged_disabled_server_bound_management_interface': len(servers) == 1 and m['name'] is not None and one(d, 'Interface') == m['name'] and one(d, 'enable') == '0',
        'dropbear_password_auth_and_forwarding_disabled': all(one(d, k) == 'off' for k in ('PasswordAuth', 'RootPasswordAuth', 'LocalPortForward', 'RemotePortForward')),
        'pending_https_single_listener_matches_management_address': len(http) == 1 and valid_ip and values(w, 'listen_https') == [str(address) + ':443'],
        'pending_http_and_redirect_absent': not values(w, 'listen_http') and one(w, 'redirect_https') in (None, '0'),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('overlay', type=Path)
    args = parser.parse_args()
    try:
        result = checks(parse(args.overlay / 'etc/config/network'), parse(args.overlay / 'etc/config/dropbear'), parse(args.overlay / 'root/inf04/uhttpd.pending'))
    except Exception:
        print(json.dumps({'pass': False, 'error': 'Input could not be checked; details withheld'}))
        return 2
    print(json.dumps({'pass': all(result.values()), 'checks': result, 'limits': 'Static UCI semantics only; no startup/runtime/exposure, VLAN port parity or AdminEdge equivalence proof. Loopback is excluded from the management-interface count.'}, indent=2))
    return 0 if all(result.values()) else 1


if __name__ == '__main__':
    raise SystemExit(main())
