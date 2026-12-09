"""Offline audit of normal benchmark logs; never connects to the device."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re


def analyze(text, rounds, apps, exit_code):
    rows = []
    starts = list(re.finditer(r'^\[app-actions\]\[([^]]+)\] starting:', text, re.M))
    decoder = json.JSONDecoder()
    counts = Counter()
    for index, match in enumerate(starts):
        app = match[1]
        counts[app] += 1
        block = text[match.end():starts[index + 1].start() if index + 1 < len(starts) else len(text)]
        # Kotlin stdout/stderr can interrupt the Python JSON between lines.
        clean = '\n'.join(line for line in block.splitlines()
                          if not line.startswith(('SamplingItem(', 'LaunchApplicationItem(', '[app-actions]')))
        result = None
        for begin in re.finditer(r'^\{', clean, re.M):
            try:
                value, _ = decoder.raw_decode(clean[begin.start():])
            except ValueError:
                continue
            if isinstance(value, dict) and value.get('app') == app and 'steps' in value:
                result = value
        result = result or {}
        completed = f'[app-actions][{app}] completed' in block
        status = result.get('status', 'MISSING_RESULT')
        ok = completed and result.get('home_verified') is True and status in {'PASS', 'COMPLETED', 'DEADLINE_RETURNED'}
        recovery = result.get('recovery', {})
        rows.append(dict(app=app, occurrence=counts[app], ok=ok, status=status,
                         home_verified=result.get('home_verified', ''),
                         restarted=recovery.get('restarted', False),
                         elapsed_seconds=result.get('elapsed_seconds', ''),
                         error=result.get('error', '') or ('missing completion/result' if not ok else ''),
                         recovery_errors='; '.join(recovery.get('errors', [])),
                         log_line=text.count('\n', 0, match.start()) + 1))
    launches = re.findall(r'LaunchApplicationItem\([^\n]*', text)
    bad_launches = [line for line in launches if not re.search(r'amStartStatus=ok(?:,|\))', line)]
    issues = []
    if exit_code:
        issues.append(f'程序退出码：{exit_code}（失败或中断）')
    order = re.search(r'^config.appOrder=(.+)$', text, re.M)
    names = order[1].strip().split(',') if order else []
    if len(names) != apps:
        issues.append(f'应用配置记录不完整：预期 {apps}，实际 {len(names)}')
    if len(launches) != rounds * apps:
        issues.append(f'启动记录不完整：预期 {rounds * apps}，实际 {len(launches)}')
    for app in names:
        n = sum(f'amStartAppName={app},' in line for line in launches)
        if n != rounds:
            issues.append(f'{app} 启动记录：预期 {rounds}，实际 {n}')
        if counts[app] != rounds:
            issues.append(f'{app} 自动操作覆盖不足或不适用：预期 {rounds}，实际 {counts[app]}')
    if bad_launches:
        issues.append(f'应用启动失败：{len(bad_launches)} 次')
    failures = [row for row in rows if not row['ok']]
    if failures:
        issues.append(f'自动操作失败或结果缺失：{len(failures)} 次')
    if re.search(r'Traceback \(most recent call last\)|Exception in thread|BUILD FAILED', text):
        issues.append('日志含 Python/JVM 异常或构建失败，需检查原始日志')
    warnings = [line for line in text.splitlines() if line.startswith('[adb]') and 'failed' in line]
    stamps = [int(x) for x in re.findall(r'SamplingItem\(sampleStamp=(\d+)', text)]
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    if not stamps:
        issues.append('没有采样记录')
    report = ['排查结果：' + ('发现问题' if issues else '已完成，未发现上述检查项错误'),
              f'启动记录 {len(launches)}/{rounds * apps}；自动操作成功 {len(rows)-len(failures)}，失败 {len(failures)}',
              'DEADLINE_RETURNED 是按操作时限正常返回，不单独计为错误。', '',
              '应用 | 成功 | 失败 | 返回中重启 | 含查询错误的运行次数']
    for app in dict.fromkeys(names + list(counts)):
        items = [row for row in rows if row['app'] == app]
        report.append(f"{app} | {sum(row['ok'] for row in items)} | {sum(not row['ok'] for row in items)} | "
                      f"{sum(bool(row['restarted']) for row in items)} | {sum(bool(row['recovery_errors']) for row in items)}")
    report += ['', '问题：'] + (issues or ['无'])
    report += [f"- {row['app']} 第 {row['occurrence']} 次：{row['status']}；{row['error']}；日志行 {row['log_line']}" for row in failures]
    report += ['', 'ADB 警告（重启时连接断开可能产生非零退出码）：'] + (warnings or ['无'])
    if gaps:
        report.append(f'实际采样间隔：平均 {sum(gaps)/len(gaps)/1000:.2f}s，最大 {max(gaps)/1000:.2f}s')
    report.append('返回重启、查询超时即使最终成功也列出供复核；本报告不证明每个业务步骤均完成。')
    return rows, '\n'.join(report) + '\n', bool(issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--rounds', type=int, required=True)
    parser.add_argument('--apps', type=int, required=True)
    parser.add_argument('--exit-code', type=int, default=0)
    args = parser.parse_args()
    rows, report, failed = analyze(args.log.read_text(encoding='utf-8', errors='replace'),
                                   args.rounds, args.apps, args.exit_code)
    target = args.log.parent / 'check_summary.txt'
    target.write_text(report, encoding='utf-8')
    if rows:
        with (args.log.parent / 'actions.csv').open('w', newline='', encoding='utf-8-sig') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(report)
    print(f'报告：{target}')
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
