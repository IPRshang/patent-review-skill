#!/usr/bin/env python3
"""extract_docs.py — 提取 IPMS 下载的案件文档文本，供 IPR 快速浏览与比对。

用法:
    python extract_docs.py <目录或文件> [--out 文本输出目录]

功能:
    - .docx: 提取段落 + 表格文本（含权利要求书/说明书/附图说明等）
    - .pdf : 提取每页文本（对比文件、检索报告 PDF 版）
    - .doc : 旧版二进制，尝试 UTF-16LE 扫描；失败则提示用 Word/LibreOffice 转 pdf 后再读
    - .dwg/.pptx 等二进制: 仅列出文件名，提示人工查看
    - 图片/附图警示: python-docx 读不到图片，脚本会**显式提醒**作者人工确认附图是否存在
                     （本案曾因只看文本漏判「摘要附图存在」，故强制提示）

依赖: pip install python-docx pdfplumber
"""
import sys, os, re, glob

def extract_docx(path):
    import docx
    d = docx.Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            for c in r.cells:
                if c.text.strip():
                    parts.append(c.text)
    # 图片检测
    imgs = len(d.inline_shapes)
    warn = f"\n[图片提示] 本 .docx 含 {imgs} 个 inline 图片对象（python-docx 无法读取其内容）。" \
           "若涉及附图/摘要附图，请人工打开原文档确认附图存在且最能说明技术方案。" if imgs else ""
    return "\n".join(parts), warn

def extract_pdf(path):
    import pdfplumber
    out = []
    with pdfplumber.open(path) as pdf:
        for i, pg in enumerate(pdf.pages):
            out.append(f"--- page {i+1} ---\n" + (pg.extract_text() or ""))
    return "\n".join(out), ""

def extract_doc_raw(path):
    data = open(path, 'rb').read()
    runs = []; cur = ""; i = 0
    while i + 1 < len(data):
        cp = int.from_bytes(data[i:i+2], 'little')
        if (0x4e00 <= cp <= 0x9fff) or (0x3000 <= cp <= 0x303f) or (0xff00 <= cp <= 0xffef) \
           or (0x30 <= cp <= 0x39) or (0x41 <= cp <= 0x5a) or (0x61 <= cp <= 0x7a) \
           or cp in (0x2026, 0x3001, 0xff0c, 0x3002, 0xff1a, 0xff08, 0xff09):
            cur += chr(cp); i += 2
        else:
            if len(cur) >= 4: runs.append(cur)
            cur = ""; i += 2
    if cur: runs.append(cur)
    return ("\n".join(runs)[:6000],
            "\n[注意] .doc 为旧版二进制，仅做 UTF-16LE 粗提，可能乱码。建议用 Word/LibreOffice 转 PDF 后读取。")

def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    target = sys.argv[1]
    out_dir = None
    if '--out' in sys.argv:
        out_dir = sys.argv[sys.argv.index('--out') + 1]
        os.makedirs(out_dir, exist_ok=True)
    files = []
    if os.path.isdir(target):
        for ext in ('*.docx', '*.pdf', '*.doc'):
            files += glob.glob(os.path.join(target, '**', ext), recursive=True)
    else:
        files = [target]
    for f in sorted(set(files)):
        ext = f.lower().rsplit('.', 1)[-1]
        try:
            if ext == 'docx': txt, warn = extract_docx(f)
            elif ext == 'pdf': txt, warn = extract_pdf(f)
            elif ext == 'doc': txt, warn = extract_doc_raw(f)
            else:
                print(f"\n===== {f} =====\n[跳过] 不支持的扩展名，请人工查看。"); continue
        except Exception as e:
            print(f"\n===== {f} =====\n[提取失败] {e}"); continue
        print(f"\n===== {f} =====\n{txt[:8000]}")
        if warn: print(warn)
        if out_dir:
            base = os.path.basename(f) + '.txt'
            open(os.path.join(out_dir, base), 'w', encoding='utf-8').write(txt + warn)

if __name__ == '__main__':
    main()
