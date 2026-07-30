import math
import os
import re
import traceback
import tkinter as tk
from tkinter import StringVar, filedialog, messagebox

from PIL import Image, ImageTk, UnidentifiedImageError

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except Exception:
    TkinterDnD = None
    DND_FILES = None


BaseWindow = TkinterDnD.Tk if TkinterDnD is not None else tk.Tk


class SplitterApp(BaseWindow):
    def __init__(self):
        super().__init__()
        self.title('ungi-2x2网格拆分器（本地版）')
        self.geometry('900x640')
        self.minsize(820, 620)
        self.configure(padx=14, pady=14)

        self.selected_path = ''
        self.preview_img = None
        self._orig = None
        self.output_format = StringVar(value='PNG')

        self._build_ui()

    def _build_ui(self):
        title = tk.Label(self, text='ungi-2x2网格拆分器（本地版）', font=('Microsoft YaHei', 15, 'bold'))
        title.pack(anchor='w')

        control = tk.Frame(self)
        control.pack(fill='x', pady=(10, 8))

        self.path_var = tk.StringVar(value='未选择图片')

        tk.Button(control, text='选择图片', width=12, command=self.choose_image).pack(side='left')
        tk.Button(control, text='开始拆分', width=12, command=self.split_image).pack(side='left', padx=8)
        tk.Button(control, text='清空', width=8, command=self.clear).pack(side='left')

        tk.Entry(control, textvariable=self.path_var, state='readonly').pack(side='left', fill='x', expand=True, padx=8)

        fmt_row = tk.Frame(self)
        fmt_row.pack(fill='x', pady=(0, 8))
        tk.Label(fmt_row, text='输出格式:').pack(side='left')
        tk.OptionMenu(fmt_row, self.output_format, 'PNG', 'JPG').pack(side='left', padx=8)

        preview_box = tk.Frame(self, bd=1, relief='sunken')
        preview_box.pack(fill='both', expand=True)
        self.canvas = tk.Canvas(preview_box, bg='#f1f1f1', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)

        if DND_FILES is not None:
            tk.Label(self, text='可直接拖拽图片到窗口中自动识别加载', fg='#777').pack(anchor='w')
            self.drop_target_register(DND_FILES)
            self.canvas.drop_target_register(DND_FILES)
            if hasattr(self, 'drop_target_bind'):
                self.drop_target_bind('<<Drop>>', self._on_drop)
                self.canvas.drop_target_bind('<<Drop>>', self._on_drop)
            elif hasattr(self, 'dnd_bind'):
                self.dnd_bind('<<Drop>>', self._on_drop)
                self.canvas.dnd_bind('<<Drop>>', self._on_drop)
            else:
                self.bind('<<Drop>>', self._on_drop)
                self.canvas.bind('<<Drop>>', self._on_drop)
        else:
            tk.Label(self, text='当前环境未检测到拖拽库 tkinterdnd2，拖拽不可用（仍可点“选择图片”）', fg='#b00020').pack(anchor='w')

        self.status = tk.StringVar(value='状态：就绪')
        tk.Label(self, textvariable=self.status, fg='#555').pack(anchor='w', pady=(8, 0))
        tk.Label(self, text='by Yunqi Feng ｜ 814278859@qq.com', fg='#6e6e6e').pack(anchor='w', pady=(4, 0))

    def _log_error(self, message: str):
        try:
            log_dir = os.path.join(os.environ.get('LOCALAPPDATA', os.getcwd()), 'GridSplitter')
            os.makedirs(log_dir, exist_ok=True)
            with open(os.path.join(log_dir, 'error.log'), 'a', encoding='utf-8') as f:
                f.write(message + '\n')
                f.write(traceback.format_exc() + '\n')
                f.write('-' * 40 + '\n')
        except Exception:
            pass

    def _parse_drop_path(self, data: str) -> str:
        if not data:
            return ''
        m = re.findall(r'{([^}]*)}|(\S+)', data)
        if not m:
            return ''
        return m[0][0] or m[0][1]

    def _on_drop(self, event):
        data = ''
        if hasattr(event, 'data'):
            data = event.data
        elif hasattr(event, 'widget'):
            data = getattr(event.widget, 'data', '')
        file_path = self._parse_drop_path(data)
        if not file_path:
            messagebox.showerror('加载失败', '未识别到有效文件路径')
            return
        if not self._load_image(file_path):
            messagebox.showerror('加载失败', '拖拽图片失败，请确认文件是图片。')

    def _load_image(self, file_path: str) -> bool:
        try:
            with Image.open(file_path) as im:
                self._orig = im.convert('RGB').copy()
            self.selected_path = file_path
            self.path_var.set(file_path)
            self.status.set('状态：已加载图片')
            self._render_preview(self._orig)
            return True
        except (FileNotFoundError, UnidentifiedImageError, OSError) as e:
            self._log_error(f'图片加载失败: {file_path}')
            self.clear()
            self._log_error(f'图片加载异常: {e}')
            return False

    def choose_image(self):
        file_path = filedialog.askopenfilename(
            title='选择图片',
            filetypes=[
                ('图片', '*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.gif'),
                ('所有文件', '*.*'),
            ],
        )
        if not file_path:
            return

        if not self._load_image(file_path):
            messagebox.showerror('加载失败', '无法打开图片，请选择有效图片文件')

    def clear(self):
        self.selected_path = ''
        self.path_var.set('未选择图片')
        self._orig = None
        self.preview_img = None
        self.canvas.delete('all')
        self.status.set('状态：就绪')

    def _render_preview(self, image: Image.Image):
        self.update_idletasks()
        w = max(1, self.canvas.winfo_width() - 6)
        h = max(1, self.canvas.winfo_height() - 6)

        src_w, src_h = image.size
        ratio = min(w / src_w, h / src_h)
        rw = max(1, int(src_w * ratio))
        rh = max(1, int(src_h * ratio))

        preview = image.copy()
        preview.thumbnail((rw, rh), Image.LANCZOS)
        self.preview_img = ImageTk.PhotoImage(preview)
        self.canvas.delete('all')
        x = (self.canvas.winfo_width() - rw) // 2
        y = (self.canvas.winfo_height() - rh) // 2
        self.canvas.create_image(x, y, image=self.preview_img, anchor='nw')

    def find_seam(self, img: Image.Image, horizontal=True):
        px = img.load()
        w, h = img.size

        if horizontal:
            min_pos = int(w * 0.38)
            max_pos = int(w * 0.62)
            mid = w // 2
        else:
            min_pos = int(h * 0.38)
            max_pos = int(h * 0.62)
            mid = h // 2

        if min_pos >= max_pos - 2:
            return mid

        best_pos = mid
        best_score = -1.0

        if horizontal:
            for x in range(min_pos, max_pos + 1):
                total = 0
                continuous = 0
                for y in range(h):
                    r1, g1, b1 = px[x - 1, y][:3]
                    r2, g2, b2 = px[x, y][:3]
                    d = abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2)
                    total += d
                    if d > 35:
                        continuous += 1
                mean = total / (h * 3 * 255)
                continuity = continuous / h
                score = mean * (0.7 + 0.3 * continuity) - 0.06 * abs(x - mid) / w
                if score > best_score:
                    best_score = score
                    best_pos = x
        else:
            for y in range(min_pos, max_pos + 1):
                total = 0
                continuous = 0
                for x in range(w):
                    r1, g1, b1 = px[x, y - 1][:3]
                    r2, g2, b2 = px[x, y][:3]
                    d = abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2)
                    total += d
                    if d > 35:
                        continuous += 1
                mean = total / (w * 3 * 255)
                continuity = continuous / w
                score = mean * (0.7 + 0.3 * continuity) - 0.06 * abs(y - mid) / h
                if score > best_score:
                    best_score = score
                    best_pos = y

        return max(1, min((w if horizontal else h) - 2, best_pos))

    def _save_piece(self, piece: Image.Image, target_path: str) -> str:
        fmt = self.output_format.get()
        if fmt == 'JPG':
            target_path = os.path.splitext(target_path)[0] + '.jpg'
            piece = piece.convert('RGB')
            piece.save(target_path, format='JPEG', quality=96, subsampling=0)
        else:
            target_path = os.path.splitext(target_path)[0] + '.png'
            piece.save(target_path, format='PNG', optimize=False)

        with Image.open(target_path) as vf:
            vf.load()

        if not os.path.exists(target_path) or os.path.getsize(target_path) == 0:
            raise RuntimeError(f'写盘失败：{target_path}')

        return target_path

    def split_image(self):
        if not self.selected_path:
            messagebox.showinfo('提示', '请先选择图片')
            return

        try:
            self.status.set('状态：处理中...')
            self.update_idletasks()

            with Image.open(self.selected_path) as image:
                image = image.convert('RGB').copy()

                w, h = image.size
                x = self.find_seam(image, horizontal=True)
                y = self.find_seam(image, horizontal=False)

                boxes = [
                    (0, 0, x, y, 'top-left'),
                    (x, 0, w, y, 'top-right'),
                    (0, y, x, h, 'bottom-left'),
                    (x, y, w, h, 'bottom-right'),
                ]

                if any((r - l) <= 0 or (b - t) <= 0 for l, t, r, b, _ in boxes):
                    raise RuntimeError('拆分参数异常，未检测到有效裁剪区域，请重试一张清晰网格图')

                src_dir = os.path.dirname(self.selected_path)
                base = os.path.basename(self.selected_path)
                out_root_name = os.path.splitext(base)[0] + '_split'
                out_dir = os.path.join(src_dir, out_root_name)
                counter = 1
                target_dir = out_dir
                while os.path.exists(target_dir):
                    target_dir = f'{out_dir}_{counter}'
                    counter += 1
                os.makedirs(target_dir, exist_ok=True)

                out_files = []
                for idx, (left, top, right, bottom, _tag) in enumerate(boxes, start=1):
                    piece = image.crop((left, top, right, bottom)).copy()
                    out_w, out_h = piece.size
                    ratio = f'{out_w // math.gcd(out_w, out_h)}x{out_h // math.gcd(out_w, out_h)}'
                    base_name = f'panel_{idx}_{out_w}x{out_h}_{ratio}'
                    out_path = os.path.join(target_dir, base_name)
                    final_file = self._save_piece(piece, out_path)
                    out_files.append(final_file)

                message = [
                    f'原图尺寸：{w}x{h}',
                    f'分界线位置：x={x}, y={y}',
                    f'输出目录：{target_dir}',
                    '输出文件：',
                ]
                message.extend([f' - {os.path.basename(p)}' for p in out_files])
                self.status.set('状态：拆分完成')
                self.update_idletasks()

            messagebox.showinfo('完成', '\n'.join(message))
            os.startfile(target_dir)
        except Exception as e:
            self.status.set('状态：失败')
            self._log_error(f'拆分失败: {e}')
            messagebox.showerror('失败', f'拆分失败：{e}')


def main():
    app = SplitterApp()
    app.mainloop()


if __name__ == '__main__':
    main()
