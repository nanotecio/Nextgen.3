# NextGen.3 (alpha)
Up to two 10 GB server storage areas on ZFS, each with a 16-digit key.

    sudo python3 NextGen3.py create tank
    sudo python3 NextGen3.py list
    sudo python3 NextGen3.py 'serve@live(OLD-KEY)'
    python3 NextGen3.py encrypt-help

Keys do not yet control access to files. Encryption is not automatic.
Not tested with real ZFS. Use only on a test machine.
