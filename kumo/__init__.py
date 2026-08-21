#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kumo — 你的外部大脑 · 本地知识引擎

零依赖、全离线、隐私优先。索引你的笔记/文档/代码,
搜索、问答、摘要、写作增强,所有能力融合一体。
"""
from __future__ import annotations
import os, re, sqlite3, json, sys, subprocess, textwrap, http.server, socketserver, urllib.parse
from pathlib import Path
from typing import Optional

__version__ = "0.3.0"
HOME = Path.home()
KUMO_DIR = HOME / ".kumo"
CONFIG_FILE = KUMO_DIR / "config.json"
INDEX_FILE = KUMO_DIR / "index.db"

DEFAULT_CONFIG = {
    "roots": [],
    "free_llm": str(HOME / "free_llm.py"),
    "anydoc2md": str(HOME / ".coomi" / "skills" / "anydoc2md" / "anydoc2md.js"),
    "slopcheck": str(HOME / "future-lab" / "slopcheck.py"),
    "persona": "cat",
}

PERSONAS = {
    "cat": {"emoji": "🐱", "greeting": "喵,我在呢～", "style": "温暖、偶尔带猫的口癖", "signature": "\n——🐱 kumo"},
    "scholar": {"emoji": "📚", "greeting": "你好,我准备好了。", "style": "严谨、清晰、有条理", "signature": ""},
    "friend": {"emoji": "💬", "greeting": "嘿,我在呢!", "style": "轻松、自然、像老朋友", "signature": "\n——kumo"},
    "minimalist": {"emoji": "", "greeting": "ready.", "style": "极简,只输出信息本身", "signature": ""},
}

def ensure_config():
    KUMO_DIR.mkdir(parents=True, exist_ok=True)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.write_text(json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2))
def load_config() -> dict:
    ensure_config(); return json.loads(CONFIG_FILE.read_text())
def save_config(cfg: dict):
    CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
def get_persona(cfg: dict) -> dict:
    return PERSONAS.get(cfg.get("persona", "cat"), PERSONAS["cat"])

class IndexEngine:
    def __init__(self, db_path=INDEX_FILE):
        self.db_path = db_path; self._conn = None
    @property
    def conn(self):
        if self._conn is None:
            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(path, title, content, dir, mtime, tokenize='unicode61')")
        return self._conn
    def rebuild(self, roots):
        self.conn.execute("DELETE FROM docs"); count = 0
        for root_str in roots:
            root = Path(root_str).expanduser().resolve()
            if not root.is_dir(): continue
            for path in sorted(root.rglob("*")):
                if path.suffix.lower() not in (".md",".txt",".py",".js",".ts",".json",".yaml",".yml",".html",".css"): continue
                if ".kumo" in path.parts or ".git" in path.parts: continue
                try: content = path.read_text(encoding="utf-8", errors="replace")
                except: continue
                if not content.strip(): continue
                m = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
                title = m.group(1).strip() if m else path.stem
                rel = str(path.relative_to(root))
                mtime = str(int(path.stat().st_mtime))
                self.conn.execute("INSERT INTO docs (path, title, content, dir, mtime) VALUES (?,?,?,?,?)", (rel, title, content[:50000], root_str, mtime))
                count += 1
        self.conn.commit(); return count
    def search(self, query, limit=10):
        terms = [t for t in re.split(r"\s+", query.strip()) if t]
        if not terms: return []
        fts_query = " OR ".join(f'"{t}"' for t in terms)
        rows = []
        try: rows = self.conn.execute("SELECT path, title, snippet(docs, 2, '[', ']', '…', 15), dir FROM docs WHERE docs MATCH ? ORDER BY rank LIMIT ?", (fts_query, limit)).fetchall()
        except: pass
        if not rows:
            for term in terms:
                like_rows = self.conn.execute("SELECT path, title, substr(content, 1, 150), dir FROM docs WHERE content LIKE ? LIMIT ?", (f"%{term}%", limit)).fetchall()
                rows.extend(like_rows)
                if len(rows) >= limit: break
        return [{"path": r[0], "title": r[1], "snippet": r[2] or "", "dir": r[3]} for r in rows[:limit]]
    def stats(self):
        n = self.conn.execute("SELECT count(*) FROM docs").fetchone()[0]
        size = sum(r[0] for r in self.conn.execute("SELECT length(content) FROM docs").fetchall())
        return {"docs": n, "chars": size, "db": os.path.getsize(self.db_path)}
    def close(self):
        if self._conn: self._conn.close(); self._conn = None

def ask_llm(question, context, llm_path):
    if not llm_path or not Path(llm_path).exists():
        return "AI 问答需要 free_llm.py。\n" + context[:500]
    prompt = f"以下是我的知识库中的相关内容。请基于这些回答问题,引用具体细节。\n\n问题: {question}\n\n相关内容:\n{context[:2000]}"
    try:
        r = subprocess.run(["python3", llm_path, prompt], capture_output=True, text=True, timeout=120)
        return r.stdout.strip().split("---")[0].strip() or "(无输出)"
    except Exception as e: return f"(LLM 失败: {e})"

def cmd_init(args):
    cfg = load_config()
    for r in args or [os.getcwd()]:
        p = Path(r).expanduser().resolve()
        if p.is_dir() and str(p) not in cfg["roots"]: cfg["roots"].append(str(p))
    save_config(cfg)
    engine = IndexEngine(); n = engine.rebuild(cfg["roots"]); engine.close()
    p = get_persona(cfg)
    print(f"{p['emoji']} kumo 已初始化: {len(cfg['roots'])} 个目录, {n} 篇文档\n  {p['greeting']}")

def cmd_search(args):
    if not args: print("用法: kumo search <关键词>"); return
    cfg = load_config()
    if not cfg["roots"]: print("请先 kumo init <目录>"); return
    engine = IndexEngine()
    if engine.stats()["docs"] == 0: engine.rebuild(cfg["roots"])
    hits = engine.search(" ".join(args)); engine.close()
    if not hits: print("无结果"); return
    for h in hits: print(f"\n📄 [{h['title']}]\n    {h['path']} ({h['dir']})\n    …{h['snippet']}…")

def cmd_ask(args):
    if not args: print("用法: kumo ask <问题>"); return
    cfg = load_config()
    if not cfg["roots"]: print("请先 kumo init <目录>"); return
    engine = IndexEngine()
    if engine.stats()["docs"] == 0: engine.rebuild(cfg["roots"])
    question = " ".join(args)
    hits = engine.search(question, limit=5)
    context = "\n".join(f"### {h['title']} ({h['path']})\n{h['snippet']}" for h in hits)
    answer = ask_llm(question, context, cfg.get("free_llm")); engine.close()
    p = get_persona(cfg)
    if not answer.startswith("(LLM"):
        print(f"{p['emoji']} {question}\n\n{answer}{p['signature']}")
    else:
        print(f"🤔 问题: {question}\n\n💡 {answer}")

def cmd_scan(args):
    cfg = load_config()
    if not cfg["roots"]: print("请先 kumo init <目录>"); return
    engine = IndexEngine(); n = engine.rebuild(cfg["roots"]); engine.close()
    print(f"✓ 扫描完成: {n} 篇文档")

def cmd_stats(args):
    cfg = load_config()
    if not cfg["roots"]: print("未初始化"); return
    engine = IndexEngine()
    if engine.stats()["docs"] == 0: engine.rebuild(cfg["roots"])
    s = engine.stats(); engine.close()
    p = get_persona(cfg)
    print(f"{p['emoji']} kumo 知识库\n  文档: {s['docs']} 篇\n  字数: {s['chars']:,}\n  索引: {s['db']/1024:.1f} KB")

def cmd_check(args):
    if not args: print("用法: kumo check <文件>"); return
    cfg = load_config()
    p = cfg.get("slopcheck")
    if not p or not Path(p).exists(): print("需要 slopcheck.py"); return
    r = subprocess.run(["python3", p, args[0]], capture_output=True, text=True, timeout=30)
    print(r.stdout or r.stderr or "(无输出)")

def cmd_persona(args):
    cfg = load_config()
    if not args:
        current = cfg.get("persona", "cat")
        print(f"当前性格: {current}\n可用: cat | scholar | friend | minimalist\n切换: kumo persona cat")
        return
    name = args[0]
    if name not in PERSONAS: print(f"未知性格: {name}"); return
    cfg["persona"] = name; save_config(cfg)
    p = PERSONAS[name]
    print(f"{p['emoji']} 性格已切换为「{name}」\n   {p['greeting']}")

def cmd_import(args):
    if not args: print("用法: kumo import <文件路径>"); return
    cfg = load_config()
    src = Path(args[0]).expanduser().resolve()
    if not src.exists(): print(f"⚠️ 文件不存在: {src}"); return
    import_dir = HOME / "kumo-imports"
    import_dir.mkdir(parents=True, exist_ok=True)
    out_name = src.stem + ".md"
    out_path = import_dir / out_name
    if src.suffix.lower() == ".md":
        out_path.write_text(src.read_text(encoding="utf-8", errors="replace"))
    else:
        anydoc = cfg.get("anydoc2md")
        if not anydoc or not Path(anydoc).exists(): print("⚠️ 需要 anydoc2md.js"); return
        try:
            r = subprocess.run(["node", anydoc, str(src), "-o", str(out_path)], capture_output=True, text=True, timeout=60)
            if r.returncode != 0: print(f"⚠️ 转换失败: {r.stderr or r.stdout}"); return
        except Exception as e: print(f"⚠️ 转换异常: {e}"); return
    import_root = str(import_dir)
    if import_root not in cfg["roots"]: cfg["roots"].append(import_root); save_config(cfg)
    engine = IndexEngine(); n = engine.rebuild(cfg["roots"]); engine.close()
    p = get_persona(cfg)
    print(f"{p['emoji']} 已导入: {src.name}\n  → {out_name}\n  知识库现共 {n} 篇文档")

def cmd_web(args):
    cfg = load_config(); port = int(args[0]) if args else 8765
    engine = IndexEngine()
    if engine.stats()["docs"] == 0 and cfg["roots"]: engine.rebuild(cfg["roots"])
    HTML = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"><title>kumo</title><style>*{box-sizing:border-box;margin:0;padding:0}body{font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;background:#f5f5f5;color:#1a1a2e}header{background:#1a1a2e;color:#fff;padding:1.5rem;text-align:center}header h1{font-size:1.8rem}main{max-width:800px;margin:1.5rem auto;padding:0 1rem}.search-box{display:flex;gap:8px;margin-bottom:1.5rem}.search-box input{flex:1;padding:12px 16px;border:2px solid #ddd;border-radius:10px;font-size:1rem}.search-box input:focus{outline:none;border-color:#e94560}.search-box button{padding:12px 24px;background:#e94560;color:#fff;border:none;border-radius:10px;font-size:1rem;cursor:pointer}.result-card{background:#fff;border-radius:12px;padding:1rem;margin-bottom:10px;box-shadow:0 1px 6px rgba(0,0,0,.06)}.result-card h3{color:#e94560;font-size:1rem}.result-card .meta{color:#888;font-size:.8rem}.result-card .snippet{color:#444;font-size:.9rem;line-height:1.5}footer{text-align:center;color:#aaa;padding:2rem;font-size:.8rem}</style></head><body><header><h1>☁️ kumo</h1><p>你的外部大脑</p></header><main><div class="search-box"><input id="q" placeholder="搜索你的知识库..." onkeydown="if(event.key==='Enter')search()"><button onclick="search()">搜索</button></div><div id="results"></div></main><script>async function search(){const q=document.getElementById('q').value.trim();if(!q)return;const r=await fetch('/search?q='+encodeURIComponent(q));const hits=await r.json();const div=document.getElementById('results');div.innerHTML=hits.length?hits.map(h=>'<div class="result-card"><h3>'+h.title+'</h3><div class="meta">'+h.path+'</div><div class="snippet">'+h.snippet+'</div></div>').join(''):'<div class="result-card">无结果</div>';}</script></body></html>"""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            if parsed.path == "/":
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers()
                self.wfile.write(HTML.encode())
            elif parsed.path == "/search":
                q = urllib.parse.parse_qs(parsed.query).get("q", [""])[0]
                if q:
                    hits = engine.search(q, limit=20)
                    self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
                    self.wfile.write(json.dumps(hits, ensure_ascii=False).encode())
                else: self.send_response(400); self.end_headers()
            else: self.send_response(404); self.end_headers()
    print(f"🌐 kumo Web UI: http://localhost:{port}")
    with socketserver.TCPServer(("", port), Handler) as httpd: httpd.serve_forever()

def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"): print(__doc__); sys.exit(0)
    if args[0] in ("-v", "--version"): print(f"kumo {__version__}"); sys.exit(0)
    ensure_config()
    cmds = {"init": cmd_init, "search": cmd_search, "ask": cmd_ask, "scan": cmd_scan, "stats": cmd_stats, "check": cmd_check, "web": cmd_web, "persona": cmd_persona, "import": cmd_import}
    if args[0] in cmds: cmds[args[0]](args[1:])
    else: print(f"未知命令: {args[0]}")

if __name__ == "__main__": main()