#!/usr/bin/env python3
"""Report renderer: reads structured analysis + workflow metadata, never raw cargo tree output."""
import argparse, json, sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    ap.add_argument('--analysis', required=True)
    ap.add_argument('--metadata', required=True)
    ap.add_argument('--output', required=True)
    args = ap.parse_args()
    analysis = json.loads(Path(args.analysis).read_text(encoding='utf-8'))
    meta = json.loads(Path(args.metadata).read_text(encoding='utf-8'))
    lines = [
        '# Rust 依赖树检查报告',
        '',
        '## 执行摘要',
        '',
        '| 项目 | 值 |',
        '| --- | --- |',
        '| 结论 | 部分完成 |',
        '| 检查状态 | partial |',
        '| 依赖节点 | %s |' % analysis.get('nodes', 0),
        '| 依赖边 | %s |' % analysis.get('edges', 0),
        '',
        '## 未验证项和环境限制',
        '',
    ]
    for item in analysis.get('unverified', []):
        lines.append('- %s' % item)
    lines.append('')
    lines.append('workflow run id: %s' % meta.get('run_id', 'unknown'))
    Path(args.output).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('[CHECK] report written:', args.output)
    print('Result: partial')
    return 0


if __name__ == '__main__':
    sys.exit(main())
