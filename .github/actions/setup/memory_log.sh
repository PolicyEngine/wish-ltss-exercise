#!/usr/bin/env bash
# Every 5 seconds: the machine's memory and swap in use, and the largest process's memory plus its swap, in MB.
proc=${PROC:-/proc}
sample() {
  # cat skips a process that ends while it is being read
  cat "$proc/meminfo" "$proc"/[0-9]*/status 2>/dev/null | awk '
    !started && !/^Name:/ { info[$1] = $2; next }
    /^Name:/ { started = 1; flush(); name = $2 }
    /^VmRSS:|^VmSwap:/ { size += $2 }
    function flush() { if (size > top) { top = size; who = name } size = 0 }
    END {
      flush()
      printf "used_mb %d swap_mb %d largest_mb %d %s\n", (info["MemTotal:"] - info["MemAvailable:"]) / 1024,
        (info["SwapTotal:"] - info["SwapFree:"]) / 1024, top / 1024, who
    }'
}
while :; do
  echo "$(date -u +%FT%TZ) $(sample)"
  [ -n "$ONCE" ] && break
  sleep 5
done
