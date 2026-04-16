#!/opt/homebrew/bin/python3.14
"""
alfred_search.py — Alfred 风格的本地搜索启动器 (macOS)

用法:
    python3 alfred_search.py

快捷键: Option + Space  唤出 / 隐藏
        ↑ ↓             选择结果
        Enter           打开选中项
        Escape          关闭

注意: 首次运行需在  系统设置 → 隐私与安全性 → 辅助功能  中授权终端 / Python。
"""

import os
import subprocess
import threading
import tkinter as tk
from tkinter import font as tkfont

from pynput import keyboard as kb

# ── 配置 ───────────────────────────────────────────────────────────────────
HOTKEY       = '<alt>+<space>'   # Option + Space
WIN_W        = 680
INPUT_H      = 64
ROW_H        = 46
MAX_RESULTS  = 9

# ── 配色（深色主题，类 Alfred）─────────────────────────────────────────────
C = {
    'bg':      '#252526',
    'in_bg':   '#1e1e1e',
    'in_fg':   '#d4d4d4',
    'accent':  '#569cd6',
    'sep':     '#3c3c3c',
    'row_sel': '#094771',
    'row_bg':  '#252526',
    'name_fg': '#d4d4d4',
    'path_fg': '#6a9955',
    'kind_fg': '#4a4a4a',
}

# ── 文件类型图标映射 ────────────────────────────────────────────────────────
EXT_ICON = {
    '.pdf': '📄', '.txt': '📝', '.md': '📝',
    '.png': '🖼️',  '.jpg': '🖼️', '.jpeg': '🖼️', '.gif': '🖼️', '.webp': '🖼️',
    '.mp4': '🎬', '.mov': '🎬', '.avi': '🎬',
    '.mp3': '🎵', '.wav': '🎵', '.flac': '🎵',
    '.zip': '🗜️',  '.tar': '🗜️', '.gz': '🗜️',
    '.py':  '🐍', '.js': '📜', '.ts': '📜', '.java': '☕', '.go': '🐹',
    '.csv': '📊', '.xlsx': '📊', '.xls': '📊',
    '.docx': '📝', '.doc': '📝', '.pptx': '📊',
    '.html': '🌐', '.css': '🎨',
    '.sh': '⚡', '.zsh': '⚡',
}


def file_icon(path: str) -> str:
    if os.path.isdir(path):
        return '📁'
    return EXT_ICON.get(os.path.splitext(path)[1].lower(), '📄')


class AlfredSearch:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()   # 启动时隐藏

        self.visible  = False
        self.results  = []
        self.sel_idx  = 0
        self._timer   = None
        self._rows: list[tk.Frame] = []

        self._build_ui()
        self._register_hotkey()

    # ──────────────────────── UI 构建 ────────────────────────────────────

    def _build_ui(self):
        r = self.root
        r.overrideredirect(True)          # 无标题栏
        r.configure(bg=C['bg'])
        r.attributes('-topmost', True)
        r.attributes('-alpha', 0.97)

        # ── 搜索行 ────────────────────────────────────────────────────
        search_bar = tk.Frame(r, bg=C['in_bg'], height=INPUT_H)
        search_bar.pack(fill='x')
        search_bar.pack_propagate(False)

        tk.Label(search_bar, text='⌕', fg=C['accent'], bg=C['in_bg'],
                 font=('Menlo', 26)).pack(side='left', padx=(14, 4))

        self.var = tk.StringVar()
        self.var.trace_add('write', self._on_type)

        self.entry = tk.Entry(
            search_bar, textvariable=self.var,
            bg=C['in_bg'], fg=C['in_fg'],
            insertbackground=C['accent'],
            relief='flat', bd=0, highlightthickness=0,
            font=tkfont.Font(family='SF Pro Display', size=20),
        )
        self.entry.pack(side='left', fill='both', expand=True, pady=12, padx=(0, 10))

        # ── 分隔线 + 结果容器 ─────────────────────────────────────────
        self.divider = tk.Frame(r, bg=C['sep'], height=1)
        self.results_frame = tk.Frame(r, bg=C['bg'])

        # ── 键盘绑定 ─────────────────────────────────────────────────
        r.bind('<Escape>',   lambda _: self._hide())
        r.bind('<Return>',   lambda _: self._open_selected())
        r.bind('<KP_Enter>', lambda _: self._open_selected())
        r.bind('<Up>',       lambda _: self._move(-1))
        r.bind('<Down>',     lambda _: self._move(+1))
        r.bind('<Tab>',      lambda _: self._move(+1))

        self._resize(INPUT_H)

    # ──────────────────────── 全局快捷键 ─────────────────────────────────

    def _register_hotkey(self):
        def activate():
            self.root.after(0, self._toggle)

        try:
            h = kb.GlobalHotKeys({HOTKEY: activate})
            h.daemon = True
            h.start()
            print(f'[alfred_search] 已注册快捷键 {HOTKEY}')
        except Exception as e:
            print(f'[alfred_search] ⚠️  快捷键注册失败: {e}')
            print('    → 请在 系统设置 › 隐私与安全性 › 辅助功能 中授权 Terminal/Python')

    # ──────────────────────── 显示 / 隐藏 ────────────────────────────────

    def _toggle(self):
        self._hide() if self.visible else self._show()

    def _show(self):
        self._center_window()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.entry.focus_set()
        self.var.set('')
        self._clear_results()
        self.visible = True

    def _hide(self):
        self.root.withdraw()
        self.visible = False

    def _center_window(self):
        sw = self.root.winfo_screenwidth()
        x  = (sw - WIN_W) // 2
        y  = 160
        self.root.geometry(f'{WIN_W}x{INPUT_H}+{x}+{y}')

    def _resize(self, h: int):
        x = self.root.winfo_x() or (self.root.winfo_screenwidth() - WIN_W) // 2
        y = self.root.winfo_y() or 160
        self.root.geometry(f'{WIN_W}x{h}+{x}+{y}')

    # ──────────────────────── 搜索逻辑 ───────────────────────────────────

    def _on_type(self, *_):
        if self._timer:
            self.root.after_cancel(self._timer)
        q = self.var.get().strip()
        if not q:
            self._clear_results()
            return
        self._timer = self.root.after(130, lambda: self._run_search(q))

    def _run_search(self, q: str):
        threading.Thread(target=self._search_worker, args=(q,), daemon=True).start()

    def _search_worker(self, q: str):
        items = []
        home  = os.path.expanduser('~')

        # ① 应用搜索
        try:
            raw = subprocess.run(
                ['mdfind', '-onlyin', '/Applications',
                 f'kMDItemDisplayName == "*{q}*"c && '
                 f'kMDItemContentType == "com.apple.application-bundle"'],
                capture_output=True, text=True, timeout=3
            ).stdout.strip()
            for p in raw.splitlines()[:5]:
                if p:
                    items.append({
                        'icon': '🚀',
                        'name': os.path.splitext(os.path.basename(p))[0],
                        'path': p,
                        'sub':  p,
                        'kind': 'App',
                    })
        except Exception:
            pass

        # ② 文件搜索（仅用户主目录）
        try:
            raw = subprocess.run(
                ['mdfind', '-name', q, '-onlyin', home],
                capture_output=True, text=True, timeout=3
            ).stdout.strip()
            for p in raw.splitlines():
                if not p or not os.path.exists(p):
                    continue
                short = p.replace(home, '~')
                items.append({
                    'icon': file_icon(p),
                    'name': os.path.basename(p),
                    'path': p,
                    'sub':  short,
                    'kind': 'File',
                })
                if len(items) >= MAX_RESULTS:
                    break
        except Exception:
            pass

        self.root.after(0, lambda: self._render_results(items[:MAX_RESULTS]))

    # ──────────────────────── 结果渲染 ───────────────────────────────────

    def _render_results(self, items: list):
        self._clear_results(resize=False)
        self.results = items
        self.sel_idx = 0

        if not items:
            self._resize(INPUT_H)
            return

        self.divider.pack(fill='x')
        self.results_frame.pack(fill='x')

        fn_name = tkfont.Font(family='SF Pro Display', size=14)
        fn_path = tkfont.Font(family='Menlo', size=11)
        fn_kind = tkfont.Font(family='Menlo', size=10)

        for i, item in enumerate(items):
            row = tk.Frame(self.results_frame, bg=C['row_bg'], height=ROW_H)
            row.pack(fill='x')
            row.pack_propagate(False)

            # 图标
            tk.Label(row, text=item['icon'], bg=C['row_bg'],
                     font=('Apple Color Emoji', 18), width=3
                     ).pack(side='left', padx=(10, 0))

            # 名称 + 路径
            info = tk.Frame(row, bg=C['row_bg'])
            info.pack(side='left', fill='both', expand=True, padx=8, pady=6)
            tk.Label(info, text=item['name'], fg=C['name_fg'], bg=C['row_bg'],
                     font=fn_name, anchor='w').pack(fill='x')
            sub = item['sub']
            if len(sub) > 68:
                sub = '…' + sub[-65:]
            tk.Label(info, text=sub, fg=C['path_fg'], bg=C['row_bg'],
                     font=fn_path, anchor='w').pack(fill='x')

            # 类型标签
            tk.Label(row, text=item['kind'], fg=C['kind_fg'], bg=C['row_bg'],
                     font=fn_kind, padx=10).pack(side='right')

            # 事件绑定
            self._bind_row(row, i)
            self._rows.append(row)

        self._highlight(0)
        self._resize(INPUT_H + len(items) * ROW_H + 4)

    def _bind_row(self, row: tk.Frame, idx: int):
        """递归给 row 及子 widget 绑定 hover + click。"""
        def on_click(_=None):
            self._highlight(idx)
            self._open(idx)

        def on_enter(_=None):
            self._highlight(idx)

        def _bind(w):
            w.bind('<Button-1>', on_click)
            w.bind('<Enter>',    on_enter)
            for child in w.winfo_children():
                _bind(child)

        _bind(row)

    def _highlight(self, idx: int):
        self.sel_idx = idx
        for i, row in enumerate(self._rows):
            color = C['row_sel'] if i == idx else C['row_bg']
            self._set_bg_recursive(row, color)

    @staticmethod
    def _set_bg_recursive(widget: tk.Widget, color: str):
        try:
            widget.configure(bg=color)
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            AlfredSearch._set_bg_recursive(child, color)

    def _clear_results(self, resize: bool = True):
        for row in self._rows:
            row.destroy()
        self._rows.clear()
        self.results.clear()
        self.sel_idx = 0
        self.divider.pack_forget()
        self.results_frame.pack_forget()
        if resize:
            self._resize(INPUT_H)

    # ──────────────────────── 打开 / 导航 ────────────────────────────────

    def _move(self, delta: int):
        if self.results:
            self._highlight((self.sel_idx + delta) % len(self.results))

    def _open_selected(self):
        if self.results:
            self._open(self.sel_idx)

    def _open(self, idx: int):
        path = self.results[idx]['path']
        subprocess.Popen(['open', path])
        self._hide()

    # ──────────────────────── 主循环 ─────────────────────────────────────

    def run(self):
        print('[alfred_search] 运行中，按 Option+Space 唤出搜索框...')
        self.root.mainloop()


if __name__ == '__main__':
    AlfredSearch().run()
