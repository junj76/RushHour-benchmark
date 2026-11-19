#!/usr/bin/env bash
# Reuse the real benchmark, then inspect its output without extra device polling.
set -uo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
rounds=3
apps=7
# Union of failures in test_terminal_20261106_144726.log and
# check_20261106_152229_xTrrXo/terminal.log. Keep fixed across reruns.
app_names="youtube,github,weather,aliexpress,gtranslate,wiki,uber"
type=0
seed=0
while (($#)); do
    case "$1" in
        --rounds|--apps|--type|--seed)
            if (($# < 2)) || [[ ! "$2" =~ ^[0-9]+$ ]]; then
                echo "参数 $1 需要非负整数" >&2; exit 2
            fi
            case "$1" in
                --rounds) rounds="$2" ;;
                --apps) apps="$2"; app_names="" ;;
                --type) type="$2" ;;
                --seed) seed="$2" ;;
            esac
            shift 2 ;;
        -h|--help)
            echo '用法: bash test_check.sh [--rounds 3] [--type 0] [--seed 0] [--apps 17]'
            echo '默认仅测最近两次运行失败的 7 个应用：youtube,github,weather,aliexpress,gtranslate,wiki,uber。'
            echo '--apps N 可切回正常列表中的前 N 个应用。'
            echo '复用正常测试：重启一次，初始化 Swap，逐轮运行应用、采样，最后汇总错误。'
            echo '请先停止其他手机测试。Ctrl+C 中断后仍生成排查报告。'
            exit 0 ;;
        *) echo "未知参数：$1" >&2; exit 2 ;;
    esac
done
command -v python3 >/dev/null || { echo '需要 python3 生成报告' >&2; exit 2; }
unset ANDROID_ADB_SERVER_HOST ANDROID_ADB_SERVER_PORT
mkdir -p logs
report_dir="$(mktemp -d "logs/check_$(date +%Y%m%d_%H%M%S)_XXXXXX")"
terminal_log="$report_dir/terminal.log"
echo "排查日志目录：$report_dir"
bash app_actions/wsl_run_app.sh --check-device > "$terminal_log" 2>&1
preflight=$?
cat "$terminal_log"
if ((preflight != 0)); then
    echo '设备预检查失败，未启动测试。' >&2
    exit "$preflight"
fi
interrupted=0
trap 'interrupted=130' INT
trap 'interrupted=143' TERM
run_args="-t $type -a $apps --rounds $rounds --seed $seed -p diagnostic"
if [[ -n "$app_names" ]]; then run_args+=" --app-names $app_names"; fi
echo "排查参数：$run_args" | tee -a "$terminal_log"
./gradlew --console=plain run --args="$run_args" 2>&1 | tee -a "$terminal_log"
codes=("${PIPESTATUS[@]}")
run_code="${codes[0]}"
if ((interrupted)); then run_code="$interrupted"; fi
if ((codes[1] != 0 && run_code == 0)); then run_code="${codes[1]}"; fi
python3 tools/check_run_log.py "$terminal_log" --exit-code "$run_code" --rounds "$rounds" --apps "$apps"
report_code=$?
if ((run_code != 0)); then exit "$run_code"; fi
exit "$report_code"
