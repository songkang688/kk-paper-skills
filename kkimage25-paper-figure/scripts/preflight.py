#!/usr/bin/env python3
"""检测当前运行环境；不推断用户本机应用或隐藏图像模型。"""
from __future__ import annotations
import importlib.util
import json
import platform
import shutil
import sys
from pathlib import Path

def main() -> int:
    needed = ['PIL', 'pptx', 'lxml', 'numpy', 'skimage']
    modules = {m: importlib.util.find_spec(m) is not None for m in needed}
    root = Path(__file__).resolve().parents[1]
    result = {
        'python': sys.version.split()[0], 'platform': platform.platform(),
        'modules': modules,
        'applications_in_current_runtime': {x: shutil.which(x) for x in ['libreoffice', 'soffice', 'pdftoppm']},
        'embedded_converter_present': (root/'vendor/kkimage-visio-ppt/SKILL.md').is_file(),
        'style_reference_count': len(list((root/'assets/style_refs').glob('*.png'))),
        'image_tool': '必须通过当前助手工具列表核实；Python 无法证明模型/账号可用',
        'native_office_verification': '未运行；不要从文件生成能力推断客户端已验证',
    }
    result['core_ready'] = all(modules[m] for m in ['PIL', 'pptx', 'lxml']) and result['embedded_converter_present']
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['core_ready'] else 1
if __name__ == '__main__':
    raise SystemExit(main())
