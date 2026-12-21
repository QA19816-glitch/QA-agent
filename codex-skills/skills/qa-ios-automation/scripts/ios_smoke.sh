#!/usr/bin/env bash
set -euo pipefail
# A booted test simulator and an existing UI test scheme are required.
if [[ $# != 4 ]]; then
  echo 'usage: bash ios_smoke.sh App.xcworkspace Scheme SIMULATOR_UDID output.xcresult' >&2
  exit 64
fi
workspace=$1
scheme=$2
device=$3
result=$4
[[ -d "$workspace" && "$workspace" == *.xcworkspace && -n "$scheme" && "$device" =~ ^[0-9a-fA-F-]{36}$ && "$result" == *.xcresult && ! -e "$result" ]] || exit 64
xcrun --find xcodebuild >/dev/null || { echo 'Full Xcode required' >&2; exit 2; }
xcrun simctl list devices booted -j | python3 -c 'import json,sys
devices=json.load(sys.stdin)["devices"]
sys.exit(0 if any(d["udid"]==sys.argv[1] and d["state"]=="Booted" for group in devices.values() for d in group) else 2)' "$device"
xcrun xcodebuild test -workspace "$workspace" -scheme "$scheme" -destination "platform=iOS Simulator,id=$device" -resultBundlePath "$result" -parallel-testing-enabled NO
test -d "$result"
