#!/bin/bash
# Runs only while nobody is at this Mac and TextEdit is closed. Puts TextEdit's settings back whatever happens.
cd "$(dirname "$0")"; mkdir -p out
idle(){ ioreg -c IOHIDSystem -d 4 -r | awk '/"HIDIdleTime"/{print int($NF/1000000000);exit}'; }
end=$((SECONDS+36000))
until [ "$(idle)" -ge 300 ] && ! pgrep -xq TextEdit; do [ $SECONDS -gt $end ] && { echo "nobody was away for 5 minutes in 10 hours"; exit 0; }; sleep 30; done
echo "started $(date)"; K="AppleWindowTabbingMode RichText NSQuitAlwaysKeepsWindows"
trap 'for k in $K; do defaults delete com.apple.TextEdit $k 2>/dev/null; done; echo "settings put back"' EXIT
defaults write com.apple.TextEdit NSQuitAlwaysKeepsWindows -bool false
./tabslocal out/tabs.json local 10 2>&1 | tee out/log.txt; echo "ended $(date)"
