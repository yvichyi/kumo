<div align="center">

# ☁️ kumo · 你的外部大脑

**搜笔记 · 问AI · 查写作 · 管文档 — 全离线、零依赖、隐私优先**

[![python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://python.org)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![GitHub Stars](https://img.shields.io/github/stars/yvichyi/kumo?style=social)](https://github.com/yvichyi/kumo)

</div>

---

## 什么是 kumo？

kumo 是你装在电脑上的**外部大脑**。

把你的笔记、文档、代码交给他,他帮你记住一切。搜索、问答、写作检测、文档导入,全部本地运行,不联网,不泄露。

他还有**四种性格**可以选择——猫、学者、朋友、极简主义者。你挑一个合得来的。

## 快速开始

```bash
pip install kumo
```

```bash
# 初始化(把你的笔记目录加进来)
kumo init ~/Notes ~/Documents

# 搜索
kumo search "Python 异步编程"

# AI 问答(需要 free_llm.py,可选)
kumo ask "我对机器学习的笔记说了什么"

# 导入文档(Word/PDF/PPT/Excel→Markdown→索引)
kumo import report.docx

# 写作检测
kumo check article.md

# 本地 Web UI
kumo web
```

## 特性

| 能力 | 说明 |
|------|------|
| 🔍 **全文搜索** | SQLite FTS5 秒级检索,中文英文都支持 |
| 💬 **AI 问答**(可选) | 搜索命中 → 本地 LLM 自然语言回答 |
| 📥 **文档导入** | Word/PDF/PPT/Excel 自动转 Markdown 并索引 |
| ✍️ **写作检测** | 融合 AI 味检测 + 美化建议 |
| 🌐 **Web UI** | 浏览器内搜索,像谷歌一样用你的知识库 |
| 🎭 **人格系统** | 4 种性格——猫/学者/朋友/极简 |
| 🔒 **隐私** | 所有数据本地,不联网,不泄露 |

## 人格系统

```bash
kumo persona           # 查看当前性格
kumo persona cat       # 🐱 喵,我在呢～
kumo persona scholar   # 📚 你好,我准备好了。
kumo persona friend    # 💬 嘿,我在呢!
kumo persona minimalist # 极简模式
```

## 命令一览

| 命令 | 说明 |
|------|------|
| `kumo init <目录>` | 初始化知识库 |
| `kumo search <词>` | 全文搜索 |
| `kumo ask <问题>` | AI 问答 |
| `kumo import <文件>` | 导入文档(自动转 Markdown) |
| `kumo scan` | 扫描新文件 |
| `kumo stats` | 知识库统计 |
| `kumo check <文件>` | 写作检测 |
| `kumo web` | 启动 Web UI |
| `kumo persona` | 切换人格 |

## 谁适合用 kumo

- **Obsidian 用户** — 给你的笔记库一个 AI 搜索引擎
- **知识工作者** — 管理技术文档、项目笔记、个人知识库
- **写作爱好者** — 检测 AI 味,优化写作风格
- **隐私敏感者** — 所有数据本地,不联网

## 路线图

- [x] v0.1 核心引擎:索引 + 搜索 + Web UI
- [x] v0.2 人格系统:猫/学者/朋友/极简
- [x] v0.3 文档导入:Word/PDF/PPT 自动转 Markdown
- [ ] v0.4 批量导入 + 目录监控
- [ ] v0.5 英文 README + 发布 PyPI
- [ ] v0.6 知识图谱可视化

## License

MIT