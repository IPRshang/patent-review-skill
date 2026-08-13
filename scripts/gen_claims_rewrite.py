#!/usr/bin/env python3
"""gen_claims_rewrite.py — 生成「权要重构方案」.docx（数据驱动，可换案复用）。

用法:
    python gen_claims_rewrite.py --spec examples/UP202600152CN_rewrite.json --out .

依赖: pip install python-docx

适用于：审核发现独权结构缺陷/申请类型错配时，给代理机构提供可直接落地的权要改写草稿。
spec 含 strategy / routes(多条路线及权要文本) / key_changes / risks。
"""
import argparse, json, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def set_cn(run, font='宋体', size=10.5, bold=False, color=None):
    run.font.name = font; run.font.size = Pt(size); run.bold = bold
    if color: run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr(); rpr.append(OxmlElement('w:rFonts'))
    rpr.find(qn('w:rFonts')).set(qn('w:eastAsia'), font)

def build(spec, out_path):
    doc = Document()
    normal = doc.styles['Normal']
    normal.font.name = '宋体'; normal.font.size = Pt(10.5)
    normal._element.get_or_add_rPr().append(OxmlElement('w:rFonts'))
    normal._element.rPr.find(qn('w:rFonts')).set(qn('w:eastAsia'), '宋体')
    normal.paragraph_format.line_spacing = 1.5

    c = spec.get('case', {})
    def H1(text):
        p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4)
        r = p.add_run(text); set_cn(r, '黑体', 13, True, RGBColor(0x1F,0x49,0x7D)); return p
    def P(text, indent=0, bold=False, color=None, size=10.5):
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(indent)
        p.paragraph_format.space_after = Pt(6); p.paragraph_format.line_spacing = 1.5
        r = p.add_run(text); set_cn(r, '宋体', size, bold, color); return p
    def claim(text, num=None):
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.5)
        p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = 1.35
        r = p.add_run((f"{num}、") if num else "· "); set_cn(r, '宋体', 10.5, True)
        r2 = p.add_run(text); set_cn(r2, '宋体', 10.5); return p

    # 标题
    t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rt = t.add_run(f"权要重构方案（{c.get('number','')}）"); set_cn(rt, '黑体', 16, True)
    st = doc.add_paragraph(); st.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = st.add_run(c.get('name','')); set_cn(rs, '宋体', 11, False, RGBColor(0x60,0x60,0x60))

    # 基本信息表
    info = [
        ("案件号", c.get('number','')), ("提案号", c.get('proposal','')),
        ("发明名称", c.get('name','')), ("申请人", c.get('applicant','')),
        ("技术联系人", c.get('contact','')), ("代理机构", c.get('agent','')),
        ("草案类型 / 检索建议", f"{c.get('type_draft','')} / 建议{c.get('type_recommended','')}"),
    ]
    tbl = doc.add_table(rows=len(info), cols=2); tbl.style='Table Grid'; tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i,(k,v) in enumerate(info):
        tbl.cell(i,0).width = Cm(4.5); tbl.cell(i,1).width = Cm(13.0)
        rk = tbl.cell(i,0).paragraphs[0].add_run(k); set_cn(rk,'黑体',10,True,RGBColor(0xFF,0xFF,0xFF))
        tbl.cell(i,0)._tc.get_or_add_tcPr().append(OxmlElement('w:shd'))
        tbl.cell(i,0)._tc.tcPr.find(qn('w:shd')).set(qn('w:fill'),'1F497D')
        rv = tbl.cell(i,1).paragraphs[0].add_run(v); set_cn(rv,'宋体',10)

    H1("一、重构策略")
    P(spec.get('strategy',''))

    H1("二、改写后权要（草稿）")
    for route in spec.get('routes', []):
        P(route.get('name',''), bold=True, color=RGBColor(0x1F,0x49,0x7D))
        if route.get('desc'): P(route['desc'])
        for ci, cl in enumerate(route.get('claims', []), 1):
            claim(cl, num=ci)

    H1("三、关键修改点")
    for kc in spec.get('key_changes', []):
        p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(0.5); p.paragraph_format.space_after = Pt(4)
        r = p.add_run(kc.get('title','')); set_cn(r,'黑体',10.5,True)
        r2 = p.add_run("：" + kc.get('detail','')); set_cn(r2,'宋体',10.5)

    H1("四、待确认风险")
    for i, rk in enumerate(spec.get('risks', []), 1):
        p = doc.add_paragraph(style='List Number'); p.paragraph_format.space_after = Pt(4)
        r = p.add_run(rk); set_cn(r,'宋体',10.5)

    doc.save(out_path)
    print("已生成:", out_path)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', required=True)
    ap.add_argument('--out', default='.')
    args = ap.parse_args()
    spec = json.load(open(args.spec, encoding='utf-8'))
    num = spec.get('case',{}).get('number','CASE')
    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, f"权要重构方案_{num}.docx")
    build(spec, out)
