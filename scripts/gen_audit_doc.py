#!/usr/bin/env python3
"""gen_audit_doc.py — 生成「专利审核意见」正式 .docx（数据驱动，可换案复用）。

用法:
    python gen_audit_doc.py --spec examples/UP202600152CN_audit.json --out .
    python gen_audit_doc.py --spec examples/UP202600151CN_audit.json

依赖: pip install python-docx

spec JSON 结构见 examples/ 下的样例。要点：
    - 行距 1.5 倍，内容精炼（默认风格）。
    - 审核依据中质检标准统一写作「泰坦质检标准」（2026-08-13 起由格力质检标准更名）。
    - findings 支持 category: 风险(R) / 实质(S) / 形式(F) / 待补(A)；自动映射严重程度色标。
"""
import argparse, json, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SEV = {
    'R': ('高风险', RGBColor(0xC0, 0x00, 0x00)),
    'S': ('实质缺陷', RGBColor(0xC0, 0x55, 0x00)),
    'F': ('形式瑕疵', RGBColor(0x80, 0x80, 0x80)),
    'A': ('待补动作', RGBColor(0x1F, 0x49, 0x7D)),
}
CAT_LABEL = {'R': '风险', 'S': '实质', 'F': '形式', 'A': '待补'}

def set_cn(run, font='宋体', size=10.5, bold=False, color=None):
    run.font.name = font
    run.font.size = Pt(size)
    run.bold = bold
    if color: run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rpr.append(OxmlElement('w:rFonts'))
    rpr.find(qn('w:rFonts')).set(qn('w:eastAsia'), font)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)

def build(spec, out_path):
    doc = Document()
    # 正文样式：1.5 倍行距
    normal = doc.styles['Normal']
    normal.font.name = '宋体'; normal.font.size = Pt(10.5)
    normal._element.get_or_add_rPr().append(OxmlElement('w:rFonts'))
    normal._element.rPr.find(qn('w:rFonts')).set(qn('w:eastAsia'), '宋体')
    normal.paragraph_format.line_spacing = 1.5

    c = spec.get('case', {})

    def H1(text):
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text); set_cn(r, '黑体', 13, True, RGBColor(0x1F, 0x49, 0x7D)); return p

    def P(text, indent=0, bold=False, color=None, size=10.5):
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(indent)
        p.paragraph_format.space_after = Pt(6); p.paragraph_format.line_spacing = 1.5
        r = p.add_run(text); set_cn(r, '宋体', size, bold, color); return p

    def bullet(text, bold_prefix=None):
        p = doc.add_paragraph(style='List Bullet'); p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.5
        if bold_prefix:
            r = p.add_run(bold_prefix); set_cn(r, '宋体', 10.5, True)
        r = p.add_run(text); set_cn(r, '宋体', 10.5); return p

    # ---- 标题 ----
    t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = t.add_run(f"专利审核意见（{c.get('number','')}）"); set_cn(rt, '黑体', 16, True)
    st = doc.add_paragraph(); st.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = st.add_run(c.get('name', '')); set_cn(rs, '宋体', 11, False, RGBColor(0x60,0x60,0x60))

    # ---- 基本信息表 ----
    info = [
        ("案件号", c.get('number','')), ("提案号", c.get('proposal','')),
        ("发明名称", c.get('name','') + (("（注：" + c['name_note'] + "）") if c.get('name_note') else "")),
        ("申请人", c.get('applicant','')), ("技术联系人", c.get('contact','')),
        ("代理机构", c.get('agent','')),
        ("草案类型 / 检索建议", f"{c.get('type_draft','')} / 建议{c.get('type_recommended','')}"),
        ("审核依据", c.get('audit_basis', "《专利法》(2020)、《专利法实施细则》(2023)、《专利审查指南2023》；集团撰写质量标准；德科内部质检规范；泰坦质检标准")),
    ]
    tbl = doc.add_table(rows=len(info), cols=2); tbl.style = 'Table Grid'; tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i,(k,v) in enumerate(info):
        tbl.cell(i,0).width = Cm(4.5); tbl.cell(i,1).width = Cm(13.0)
        rk = tbl.cell(i,0).paragraphs[0].add_run(k); set_cn(rk,'黑体',10,True,RGBColor(0xFF,0xFF,0xFF)); shade(tbl.cell(i,0),'1F497D')
        rv = tbl.cell(i,1).paragraphs[0].add_run(v); set_cn(rv,'宋体',10)

    # ---- 一、总体结论 ----
    H1("一、总体结论")
    P(spec.get('summary',''))

    # ---- 二、审核意见汇总表 ----
    H1("二、审核意见汇总")
    findings = spec.get('findings', [])
    ct = doc.add_table(rows=len(findings)+1, cols=5); ct.style = 'Table Grid'; ct.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = ["编号","类型","问题","法条/规范","严重程度"]
    for ci,h in enumerate(hdr):
        cell = ct.cell(0,ci); p=cell.paragraphs[0]; r=p.add_run(h)
        set_cn(r,'黑体',10,True,RGBColor(0xFF,0xFF,0xFF)); shade(cell,'1F497D')
    for ri,f in enumerate(findings, start=1):
        cat = f.get('category','S'); label,col = CAT_LABEL.get(cat,'实质'), SEV.get(cat,('',''))[1]
        sev = SEV.get(cat,('',''))[0]
        vals = [f.get('code',''), label, f.get('title',''), f.get('laws',''), sev]
        for ci,v in enumerate(vals):
            cell = ct.cell(ri,ci); p=cell.paragraphs[0]; r=p.add_run(v)
            set_cn(r,'宋体',9.5, bold=(ci in (0,4)), color=(col if ci==4 else None))
            if ri % 2 == 0: shade(cell,'F2F5FB')

    # ---- 三、详细意见 ----
    H1("三、详细审核意见")
    for f in findings:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(3)
        r = p.add_run(f"{f.get('code','')} {f.get('title','')}"); set_cn(r,'黑体',11,True, RGBColor(0xC0,0x00,0x00) if f.get('category')=='R' else RGBColor(0x1F,0x49,0x7D))
        bullet(f.get('detail',''), bold_prefix="论证：")
        bullet(f.get('suggestion',''), bold_prefix="建议：")

    # ---- 四、修改清单（按优先级） ----
    H1("四、修改清单（按优先级）")
    for item in spec.get('checklist', []):
        bullet(item.get('note',''), bold_prefix=f"[{item.get('priority','')}] {item.get('item','')}：")

    # ---- 五、竞争对手及行业公开 ----
    if spec.get('competitor_note'):
        H1("五、竞争对手及行业公开情况")
        P(spec['competitor_note'])

    # ---- 六、待确认事项 ----
    H1("六、待确认事项")
    for i,q in enumerate(spec.get('confirm_items', []), 1):
        bullet(q, bold_prefix=f"{i}. ")

    # ---- 七、附件说明 ----
    H1("七、附件说明")
    P(spec.get('attachments', "本意见依据 IPMS 下载的初稿、技术交底书、检索报告及对比文件评估；相关文档见案件目录。"))

    doc.save(out_path)
    print("已生成:", out_path)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', required=True, help='审核意见 JSON spec 路径')
    ap.add_argument('--out', default='.', help='输出目录')
    args = ap.parse_args()
    spec = json.load(open(args.spec, encoding='utf-8'))
    num = spec.get('case',{}).get('number','CASE')
    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, f"专利审核意见_{num}.docx")
    build(spec, out)
