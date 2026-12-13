#!/usr/bin/env python3
"""Prepare private image inputs in an encrypted workspace; never deploy them."""
import hashlib, ipaddress, json, os, pathlib, re, shutil, stat, subprocess, sys
def require(condition, message):
    if not condition:
        raise SystemExit(message)

def read_once(path):
    # Bind the opened regular file, deny symlinks/FIFOs, and bound memory use.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode), 'Input is not a regular file')
        data = stream.read(1024 * 1024 + 1)
        require(len(data) <= 1024 * 1024, 'Input is too large')
        return data

os.umask(0o077)
bundle, output = map(pathlib.Path, sys.argv[1:3])
require(not output.exists(), 'Refuse to overwrite an existing overlay')
meta = json.loads(read_once(bundle / 'bundle.json'))
verified = {}
names = ['network', 'poe', 'dropbear', 'uhttpd', 'authorized_keys']
for name in names:
    data = read_once(bundle / name)
    require(hashlib.sha256(data).hexdigest() == meta['files'][name], 'Input digest mismatch')
    verified[name] = data
require(verified['authorized_keys'].startswith((b'ssh-rsa ', b'ssh-ed25519 ')), 'Unexpected public-key format')
require(len(verified['authorized_keys'].splitlines()) == 1, 'Expected one public client key')
key_check = subprocess.run(['ssh-keygen', '-l', '-f', '/dev/stdin'], input=verified['authorized_keys'], capture_output=True, timeout=10)
require(key_check.returncode == 0, 'Public client key failed OpenSSH validation')
require(int(key_check.stdout.split()[0]) >= 2048 if verified['authorized_keys'].startswith(b'ssh-rsa ') else True, 'RSA client key is too small')
recipe = pathlib.Path(__file__).resolve().parent
network = verified['network'].decode('utf-8')
lan = network[network.index("config interface 'lan'"):]
ip = re.search(r"option ipaddr '([^']+)'", lan)[1]
mask = re.search(r"option netmask '([^']+)'", lan)[1]
interface = ipaddress.IPv4Interface(ip + '/' + mask)
mapping = {'network':'etc/config/network', 'poe':'etc/config/poe', 'dropbear':'etc/config/dropbear', 'uhttpd':'root/inf04/uhttpd.pending', 'authorized_keys':'etc/dropbear/authorized_keys'}
output.mkdir(mode=0o700)
for name, target in mapping.items():
    f = output / target
    f.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    f.write_bytes(verified[name])
    f.chmod(0o600)
for name, target in [('deployment-defaults.sh','etc/uci-defaults/99-inf04-staging'), ('enable-web-after-password.sh','usr/sbin/inf04-enable-web')]:
    f = output / target
    f.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.copyfile(recipe / name, f)
    f.chmod(0o755)
# Standard image directories remain traversable; sensitive directories stay root-only.
for folder in sorted(output.rglob('*')):
    if folder.is_dir():
        folder.chmod(0o755)
for relative in ['etc/dropbear', 'root', 'root/inf04']:
    (output / relative).chmod(0o700)
fragment = output / 'preinit.config'
fragment.write_text('CONFIG_IMAGEOPT=y\nCONFIG_PREINITOPT=y\nCONFIG_TARGET_PREINIT_IP=' + json.dumps(ip) + '\nCONFIG_TARGET_PREINIT_NETMASK=' + json.dumps(mask) + '\nCONFIG_TARGET_PREINIT_BROADCAST=' + json.dumps(str(interface.network.broadcast_address)) + '\n')
fragment.chmod(0o600)
# This fragment is a build input, not an image root file; the driver excludes it.
print('Private deployment overlay prepared; no password or private key included; nothing deployed.')
