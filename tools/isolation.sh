set -eu
bwrap --unshare-all --die-with-parent --clearenv --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --tmpfs /tmp --proc /proc -- /usr/bin/python3 -IS - <<'PY'
import os
assert not os.path.exists("/dev/video0") and not os.path.exists("/home")
assert os.listdir('/sys/class/net')==['lo'] if os.path.exists('/sys/class/net') else len(open('/proc/net/dev').read().splitlines())==3
assert not os.environ.get('HOME')
open('/tmp/ok','w').close()
try:open('/usr/jah-test','w').close()
except OSError as e:print('write denied',e)
else:raise RuntimeError('writable mount')
print(open('/proc/net/dev').read())
PY
