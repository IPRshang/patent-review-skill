# patent-review-skill

珠海泰坦新动力电子有限公司 **IPR 专利初审技能**（WorkBuddy 技能，可复制、可改进）。

把「代理人初稿 → IPR 审核意见 + 权要重构建议」这一流程标准化、可复用，覆盖：
**IPMS 案件下载 → 文档理解 → 法律法规/泰坦质检标准符合性审核 → 三步法新创性评估 → 竞争对手同主题公开监控 → 正式审核意见/权要重构方案生成**。

> 目标：让重复、可标准化的 IPR 初审工作自动化，使审核可追溯、可复制、可改进，逐步"解放 IPR"。

## 目录结构

```
patent-review-skill/
├── SKILL.md                      # 技能主文档（流程/清单/三步法/坑/迭代指引）
├── README.md
├── LICENSE                       # MIT
├── references/                   # 经验沉淀的"知识库"
│   ├── review_checklist.md       # 形式/实质/新创性 审查清单（R/S/F/A）
│   ├── sanbuhfa_method.md        # 三步法评估模板
│   ├── competitors.md            # 竞争对手 & 行业公开监控清单
│   └── laws.md                   # 审核依据与法条索引
├── scripts/                      # 可运行脚本（凭据均参数化，无硬编码）
│   ├── ipms_downloader.js        # 登录 IPMS 按案件号批量下载文档
│   ├── extract_docs.py           # 提取 docx/pdf/doc 文本（强制提示图片需人工确认）
│   ├── gen_audit_doc.py          # 数据驱动生成《专利审核意见》.docx
│   └── gen_claims_rewrite.py     # 数据驱动生成《权要重构方案》.docx
├── templates/                    # JSON spec 模板（audit_opinion.md / claim_rewrite.md）
└── examples/                     # 可直接跑的示例（152 功率板 / 151 防反接VGaN）
    ├── UP202600152CN_audit.json
    ├── UP202600152CN_rewrite.json
    └── UP202600151CN_audit.json
```

## 快速上手

```bash
# 0) 依赖
npm i playwright && npx playwright install chromium
pip install python-docx pdfplumber

# 1) 下载案件文档（凭据走参数/环境变量，绝不写死）
node scripts/ipms_downloader.js --user <账号> --password <密码> --case UP202600152CN --out ./downloads

# 2) 提取文本审阅（.docx/.pdf/.doc；图片会提示人工确认）
python scripts/extract_docs.py ./downloads --out ./texts

# 3) 生成审核意见 .docx
python scripts/gen_audit_doc.py --spec examples/UP202600152CN_audit.json --out .

# 4) 生成权要重构方案 .docx（如需）
python scripts/gen_claims_rewrite.py --spec examples/UP202600152CN_rewrite.json --out .
```

## 审核分层（R/S/F/A）

| 层级 | 含义 | 典型表现 |
|---|---|---|
| **R 风险** | 影响授权/无效，须决策 | 申请类型错配（建议实用新型却写发明）、公开不充分、创造性硬伤、CF 极近 |
| **S 实质** | 权要本身缺陷 | 缺必特/非必特、不清楚、不支持、功能性限定过宽 |
| **F 形式** | 可机检修正的撰写瑕疵 | 名称不一致、反斜杠、缺括号、"的的"、实用新型缺摘要附图 |
| **A 待补** | IPR 主动补 | 竞争对手同主题检索、向发明人确认拓扑/申请类型 |

## 关键经验（实战踩过的坑）

1. **python-docx 读不出图片** → 判断附图必须人工打开原文档确认（曾误判"摘要附图缺失"）。
2. **.doc 检索报告本机无 Word 无法解析** → 退而基于对比文件 PDF 评估，并在意见中注明限制。
3. **IPMS 是 SPA** → 下载前须 `waitForSelector('.el-tabs__item')`，`networkidle` 会过早触发。
4. **术语误读** → "双向 Buck-Boost"＝正向Buck/反向Boost（非升降压）；VGaN＝双向氮化镓器件（两颗MOS集成，结构不同于MOS）。**疑点先问技术联系人，澄清结论回写意见。**
5. **凭据绝不入库** → 账号密码、IPMS 会话 cookies、auth_state.json 不写死、不提交。

## 迭代建议

- 新对比文件/新坑 → 更新 `references/`。
- 新竞争对手 → 更新 `competitors.md`。
- 新案件类型 → 在 `examples/` 增加 spec，沉淀标准范式。
- 输出格式调整 → 改 `scripts/gen_*.py`。

## License

MIT — 公司内部使用与持续改进。
