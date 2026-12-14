if [ "$(id -u)" = 0 ]; then echo "процес працює від root"; exit 1; fi
bad=$(find /srv ! -user root -o -perm /022 -o ! -perm -444 -o -type d ! -perm -111 2>&1)
if [ -n "$bad" ]; then echo "$bad"; exit 1; fi
