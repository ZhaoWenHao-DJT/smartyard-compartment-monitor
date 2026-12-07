#!/usr/bin/env bash
# Run on a Linux display, for example with xvfb-run -a.
set -euo pipefail
: "${YARD_EVIDENCE:?Set YARD_EVIDENCE to the screenshot directory}"
cd /root/yard_ws
mkdir -p "$YARD_EVIDENCE"
export ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=47 TERM=xterm
export RCUTILS_COLORIZED_OUTPUT=0 PYTHONUNBUFFERED=1 LC_ALL=C.UTF-8

terminal() {
    local id="$1" command="$2"
    local runner="/tmp/yard-$id.sh"
    cat > "$runner" <<EOF
#!/usr/bin/env bash
set -eo pipefail
cd /root/yard_ws
source /opt/ros/humble/setup.bash
if [[ -f install/setup.bash ]]; then source install/setup.bash; fi
export PS4='$ '
set -x
$command
EOF
    xterm -title "YARD-$id" -geometry 104x24 -fn 9x15 -bg '#19232d' -fg '#ffffff' \
        -hold -e bash -c 'set -o pipefail; bash "$1" 2>&1 | tee "$2"; echo "${PIPESTATUS[0]}" > "$3"' \
        _ "$runner" "$YARD_EVIDENCE/$id.log" "/tmp/yard-$id.exit" &
}
expect() {
    local id="$1" pattern="$2" seconds="$3"
    for ((i=0; i<seconds; i++)); do
        if [[ -f "$YARD_EVIDENCE/$id.log" ]] && grep -Eq "$pattern" "$YARD_EVIDENCE/$id.log"; then return; fi
        if [[ -f "/tmp/yard-$id.exit" ]]; then break; fi
        sleep 1
    done
    cat "$YARD_EVIDENCE/$id.log" 2>/dev/null || true
    echo "Missing output in $id: $pattern" >&2
    return 1
}
capture() {
    local id="$1" wid
    wid=$(xdotool search --name "^YARD-${id}$" | tail -1)
    xdotool windowraise "$wid"
    sleep 0.4
    xwd -silent -id "$wid" | convert xwd:- -strip "$YARD_EVIDENCE/$id.png"
}
terminal build 'grep PRETTY_NAME /etc/os-release
uname -r
python3 --version
printenv ROS_DISTRO
colcon build --event-handlers console_cohesion-'
expect build 'Summary: 2 packages finished' 420
capture build

terminal monitor 'ros2 run yard_monitor monitor'
terminal publisher 'ros2 run yard_monitor sensor'
expect monitor 'RX #[0-9]+' 60
sleep 3
capture publisher
capture monitor

terminal service "ros2 service call /yard/latest yard_interfaces/srv/GetLatest '{}'"
expect service 'available=True' 60
capture service

terminal action "ros2 action send_goal /yard/sample yard_interfaces/action/SampleEnvironment '{samples: 3}' --feedback"
expect action 'SUCCEEDED' 70
grep -Eq 'mean_temperature_c: 23\.0' "$YARD_EVIDENCE/action.log"
grep -Eq 'mean_humidity_pct: 63\.0' "$YARD_EVIDENCE/action.log"
capture action
