#!/bin/bash
# sim.sh <iOS version>: boots an iPhone simulator with that runtime, prints UDID to $GITHUB_ENV
set -x
V=$1
sw_vers
xcodebuild -version
ls -d /Applications/Xcode*.app
xcrun simctl list runtimes
have() { xcrun simctl list runtimes -j | python3 -c "
import json,sys
r=[x for x in json.load(sys.stdin)['runtimes'] if x['platform']=='iOS' and x['version'].startswith('$V') and x['isAvailable']]
print(r[0]['identifier'] if r else '')"; }
RT=$(have)
if [ -z "$RT" ]; then
  time sudo xcodebuild -downloadPlatform iOS -buildVersion $V 2>&1 | tail -5
  RT=$(have)
fi
[ -n "$RT" ] || exit 1
for T in iPhone-16 iPhone-15 iPhone-14; do
  U=$(xcrun simctl create probe com.apple.CoreSimulator.SimDeviceType.$T $RT) && break
done
xcrun simctl boot $U
xcrun simctl bootstatus $U -b | tail -3
echo "UDID=$U" >> $GITHUB_ENV
cd "$(dirname "$0")"; python3 auto.py $U
