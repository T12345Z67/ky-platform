# 考研择校台

中立信息聚合与择校辅助（Streamlit + 示范校库 + 可选 DeepSeek API）。

**详细需求：** [`择校择专业/平台版-需求分析说明书.md`](择校择专业/平台版-需求分析说明书.md)  
**开发清单：** [`择校择专业/平台版-技术架构与开发清单.md`](择校择专业/平台版-技术架构与开发清单.md)

## 功能（一期）

- 择校：槽位澄清（方向硬门槛）→ 示范库冲/稳/保短名单
- 库内院校对比；**近三年一志愿复试线**优先展示；缺精确报录比/录取最低分则明示「暂未收录」，禁止编造
- 院线 ≠ 录取最低分；`confidence=low` 含国家线参考或口径冲突，须核对研院
- 复试 / 调剂：信息与官方链接聚合（固定模板）
- 公开政策 FAQ；硬安全拒答；不做培训班销售

## 安装与启动

```bash
cd chatbot
python -m pip install -r requirements.txt
streamlit run app.py
```

可选：复制 `.env.example` 为 `.env` 填写 `DEEPSEEK_API_KEY`（无 Key 时仍可展示结构化短名单/链接包）。

## 测试

```bash
cd chatbot
python tests/test_domain_router.py
python tests/test_school_slots.py
python tests/test_school_retriever.py
python tests/test_platform_acceptance.py
```

## 数据

| 文件 | 说明 |
|------|------|
| `data/schools_demo.json` | 示范校库 |
| `data/link_packs.json` | 复试/调剂/查证链接 |
| `data/faq.json` | 政策 FAQ（业务 B* 已归档至 `data/archive/`） |

## 免责

示范数据仅供参考，以研招网与招生单位最新简章为准；不构成录取承诺；不隶属某一培训机构。
