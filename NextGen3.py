#!/usr/bin/env python3
"""NextGen.3 (alpha): up to two 10 GB server storage areas on ZFS, each with a 16-digit key.

    sudo python3 nextgen3.py create POOL        make a server (maximum 2)
    sudo python3 nextgen3.py list
    sudo python3 nextgen3.py 'serve@live(OLD-KEY)'   replace a key
    python3 nextgen3.py encrypt-help            how to require SMB encryption

The keys identify servers. They do NOT yet control who can read the files.
"""
import hashlib, hmac, json, os, re, secrets, subprocess, sys, time

STATE = "/var/lib/xld/nextgen3.json"
MAX_SERVERS, QUOTA = 2, "10G"

def load():
    try:
        with open(STATE) as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save(servers):
    os.makedirs(os.path.dirname(STATE), mode=0o700, exist_ok=True)
    fd = os.open(STATE + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(servers, f)
    os.replace(STATE + ".tmp", STATE)

def zfs(*args):
    subprocess.run(["zfs", *args], check=True)

def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()

def new_key():
    k = f"{secrets.randbelow(10**16):016d}"
    return k, "-".join(k[i:i + 4] for i in range(0, 16, 4))

def create(pool):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,49}", pool):
        return "That is not a pool name."
    servers = load()
    if len(servers) >= MAX_SERVERS:
        return "Maximum of 2 servers reached."
    dataset = f"{pool}/xld-server{len(servers) + 1}"
    zfs("create", "-o", f"quota={QUOTA}", dataset)  # fails if it already exists
    key, shown = new_key()
    save(servers + [{"dataset": dataset, "key": digest(key)}])
    return f"Created {dataset} (limit {QUOTA}).\nKey: {shown}\nWrite it down. It is not shown again."

def rotate(old):
    old = old.replace("-", "").replace(" ", "")
    servers = load()
    for s in servers:
        if hmac.compare_digest(s["key"], digest(old)):
            key, shown = new_key()
            s["key"] = digest(key)
            save(servers)
            return f"{s['dataset']} new key: {shown}\nThe previous key no longer works."
    time.sleep(2)  # slows guessing
    return "Key not recognised."

def listing():
    return "\n".join(f"{s['dataset']}  limit {QUOTA}" for s in load()) or "No servers yet."

ENCRYPT_HELP = """To require encryption for Windows (SMB) sharing, add this under [global]
in /etc/samba/smb.conf, then run: sudo systemctl restart smbd
    server smb encrypt = required
Older devices without SMB3 will no longer connect. This does not encrypt NFS."""

def main(args):
    if args == ["encrypt-help"]:
        return ENCRYPT_HELP
    if not args:
        return __doc__
    if os.geteuid() != 0:
        return "Run with sudo."
    if len(args) == 2 and args[0] == "create":
        return create(args[1])
    if args == ["list"]:
        return listing()
    m = re.fullmatch(r"serve@live\((.*)\)", " ".join(args))
    return rotate(m.group(1)) if m else __doc__

if __name__ == "__main__":
    try:
        print(main(sys.argv[1:]))
    except (OSError, subprocess.CalledProcessError, ValueError) as e:
        sys.exit(f"Failed: {e}")
