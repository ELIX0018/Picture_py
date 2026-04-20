import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from urllib import request, error
from urllib.parse import urljoin, urlparse
from html.parser import HTMLParser
from io import BytesIO
import re

class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
    
    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            for attr, value in attrs:
                if attr in ('src', 'data-src', 'data-original'):
                    if value and value not in self.images:
                        self.images.append(value)

class ImagePreviewWindow(tk.Toplevel):
    def __init__(self, parent, image_url, base_url):
        super().__init__(parent)
        self.title("图片预览")
        self.geometry("800x600")
        self.minsize(400, 300)
        
        self.image_url = image_url
        self.base_url = base_url
        self.full_url = self.get_full_url()
        
        self.create_widgets()
        self.load_image()
        
    def get_full_url(self):
        parsed = urlparse(self.image_url)
        if parsed.scheme:
            return self.image_url
        return urljoin(self.base_url, self.image_url)
    
    def create_widgets(self):
        self.info_frame = ttk.Frame(self, padding=10)
        self.info_frame.pack(fill=tk.X)
        
        ttk.Label(self.info_frame, text="图片URL:").pack(anchor=tk.W)
        self.url_label = ttk.Label(self.info_frame, text=self.full_url, wraplength=750, foreground="blue")
        self.url_label.pack(anchor=tk.W)
        
        self.canvas_frame = ttk.Frame(self)
        self.canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.scroll_y = ttk.Scrollbar(self.canvas_frame, orient=tk.VERTICAL)
        self.scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.scroll_x = ttk.Scrollbar(self.canvas_frame, orient=tk.HORIZONTAL)
        self.scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.canvas = tk.Canvas(self.canvas_frame, bg='#f0f0f0',
                                xscrollcommand=self.scroll_x.set,
                                yscrollcommand=self.scroll_y.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.scroll_y.config(command=self.canvas.yview)
        self.scroll_x.config(command=self.canvas.xview)
        
        self.status_label = ttk.Label(self, text="正在加载图片...", padding=10)
        self.status_label.pack(fill=tk.X)
        
        button_frame = ttk.Frame(self, padding=10)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="复制图片URL", command=self.copy_url).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="在浏览器中打开", command=self.open_in_browser).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="关闭", command=self.destroy).pack(side=tk.RIGHT, padx=5)
    
    def load_image(self):
        try:
            self.after(100, self._do_load)
        except Exception as e:
            self.status_label.config(text=f"加载失败: {str(e)}")
    
    def _do_load(self):
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            req = request.Request(self.full_url, headers=headers)
            with request.urlopen(req, timeout=30) as response:
                image_data = response.read()
            
            self.photo = None
            
            try:
                from PIL import Image, ImageTk
                image = Image.open(BytesIO(image_data))
                self.photo = ImageTk.PhotoImage(image)
                self.image_width, self.image_height = image.size
            except ImportError:
                self.photo = tk.PhotoImage(data=image_data)
                self.image_width = self.photo.width()
                self.image_height = self.photo.height()
            
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
            self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))
            
            self.status_label.config(text=f"图片尺寸: {self.image_width} x {self.image_height} 像素")
            
        except error.HTTPError as e:
            self.status_label.config(text=f"HTTP错误: {e.code} - {e.reason}")
        except error.URLError as e:
            self.status_label.config(text=f"URL错误: {str(e.reason)}")
        except Exception as e:
            self.status_label.config(text=f"加载失败: {str(e)}")
    
    def copy_url(self):
        self.clipboard_clear()
        self.clipboard_append(self.full_url)
        messagebox.showinfo("提示", "图片URL已复制到剪贴板")
    
    def open_in_browser(self):
        import webbrowser
        webbrowser.open(self.full_url)

class ImageCrawlerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("网络图片提取器")
        self.root.geometry("900x700")
        self.root.minsize(600, 500)
        
        self.base_url = ""
        self.images = []
        
        self.create_widgets()
        self.setup_styles()
        
    def setup_styles(self):
        style = ttk.Style()
        style.configure('Title.TLabel', font=('Microsoft YaHei UI', 12, 'bold'))
        style.configure('Status.TLabel', font=('Microsoft YaHei UI', 9))
        
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = ttk.Label(main_frame, text="网络图片提取器", style='Title.TLabel')
        title_label.pack(pady=(0, 10))
        
        url_frame = ttk.LabelFrame(main_frame, text="输入网址", padding=10)
        url_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(url_frame, text="网址:").pack(side=tk.LEFT, padx=(0, 5))
        
        self.url_entry = ttk.Entry(url_frame, width=60)
        self.url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.url_entry.bind('<Return>', lambda e: self.start_crawl())
        
        self.crawl_btn = ttk.Button(url_frame, text="获取图片", command=self.start_crawl)
        self.crawl_btn.pack(side=tk.LEFT, padx=(5, 0))
        
        self.clear_btn = ttk.Button(url_frame, text="清空", command=self.clear_all)
        self.clear_btn.pack(side=tk.LEFT, padx=5)
        
        source_frame = ttk.LabelFrame(main_frame, text="网页源码", padding=10)
        source_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.source_text = scrolledtext.ScrolledText(
            source_frame, wrap=tk.WORD, width=80, height=10,
            font=('Consolas', 9), state=tk.DISABLED
        )
        self.source_text.pack(fill=tk.BOTH, expand=True)
        
        result_frame = ttk.LabelFrame(main_frame, text="提取的图片链接 (共 0 张)", padding=10)
        result_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        self.result_frame = result_frame
        
        columns = ('index', 'url')
        self.tree = ttk.Treeview(result_frame, columns=columns, show='headings', height=8)
        
        self.tree.heading('index', text='序号')
        self.tree.heading('url', text='图片链接')
        self.tree.column('index', width=50, stretch=tk.NO)
        self.tree.column('url', width=700)
        
        scrollbar_y = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(result_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        self.tree.grid(row=0, column=0, sticky='nsew')
        scrollbar_y.grid(row=0, column=1, sticky='ns')
        scrollbar_x.grid(row=1, column=0, sticky='ew')
        
        result_frame.grid_rowconfigure(0, weight=1)
        result_frame.grid_columnconfigure(0, weight=1)
        
        self.tree.bind('<Double-1>', self.on_tree_double_click)
        self.tree.bind('<Return>', self.on_tree_double_click)
        
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        
        self.status_label = ttk.Label(status_frame, text="就绪", style='Status.TLabel', relief=tk.SUNKEN, anchor=tk.W, padding=(10, 2))
        self.status_label.pack(fill=tk.X)
        
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, padx=10, pady=2)
        
    def start_crawl(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("提示", "请输入网址")
            return
        
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, url)
        
        self.base_url = url
        self.crawl_btn.config(state=tk.DISABLED)
        self.status_label.config(text="正在连接...")
        self.progress.start()
        
        self.root.after(100, lambda: self.do_crawl(url))
        
    def do_crawl(self, url):
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            req = request.Request(url, headers=headers)
            
            self.status_label.config(text="正在获取网页内容...")
            with request.urlopen(req, timeout=30) as response:
                content_type = response.headers.get('Content-Type', '')
                if 'charset=' in content_type:
                    charset = content_type.split('charset=')[-1].split(';')[0]
                else:
                    charset = 'utf-8'
                
                html_content = response.read()
                try:
                    html_text = html_content.decode(charset)
                except:
                    try:
                        html_text = html_content.decode('gbk')
                    except:
                        html_text = html_content.decode('utf-8', errors='ignore')
            
            self.source_text.config(state=tk.NORMAL)
            self.source_text.delete(1.0, tk.END)
            self.source_text.insert(tk.END, html_text)
            self.source_text.config(state=tk.DISABLED)
            
            self.status_label.config(text="正在提取图片链接...")
            self.images = []
            
            parser = ImageParser()
            parser.feed(html_text)
            self.images = parser.images
            
            img_pattern = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)
            for match in img_pattern.finditer(html_text):
                img_url = match.group(1)
                if img_url and img_url not in self.images:
                    self.images.append(img_url)
            
            self.update_image_list()
            
            self.status_label.config(text=f"完成！共找到 {len(self.images)} 张图片")
            
        except error.HTTPError as e:
            error_msg = f"HTTP错误: {e.code} - {e.reason}"
            self.status_label.config(text=error_msg)
            messagebox.showerror("错误", error_msg)
        except error.URLError as e:
            error_msg = f"网络错误: {str(e.reason)}"
            self.status_label.config(text=error_msg)
            messagebox.showerror("错误", error_msg)
        except Exception as e:
            error_msg = f"错误: {str(e)}"
            self.status_label.config(text=error_msg)
            messagebox.showerror("错误", error_msg)
        finally:
            self.progress.stop()
            self.crawl_btn.config(state=tk.NORMAL)
    
    def update_image_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.result_frame.config(text=f"提取的图片链接 (共 {len(self.images)} 张)")
        
        for idx, img_url in enumerate(self.images, 1):
            display_url = img_url if len(img_url) < 100 else img_url[:100] + "..."
            self.tree.insert('', tk.END, values=(idx, img_url))
    
    def on_tree_double_click(self, event):
        selected_item = self.tree.selection()
        if selected_item:
            item = self.tree.item(selected_item[0])
            img_url = item['values'][1]
            ImagePreviewWindow(self.root, img_url, self.base_url)
    
    def clear_all(self):
        self.url_entry.delete(0, tk.END)
        self.source_text.config(state=tk.NORMAL)
        self.source_text.delete(1.0, tk.END)
        self.source_text.config(state=tk.DISABLED)
        
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        self.result_frame.config(text="提取的图片链接 (共 0 张)")
        self.status_label.config(text="就绪")
        self.images = []
        self.base_url = ""

def main():
    root = tk.Tk()
    app = ImageCrawlerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
