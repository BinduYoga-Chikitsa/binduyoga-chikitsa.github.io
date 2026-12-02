#!/usr/bin/env python3
"""Yoga Chikitsa 建置／檢查（純靜態網站，index.html 本身就是原始碼）：
1. 掃描機密與個人資訊，發現就停止
2. 重新計算內嵌程式的 CSP sha256 雜湊（script-src 不使用 'unsafe-inline'）
3. 依網站內容更新 Service Worker 版本，讓網站更新時舊快取被清掉
"""
import base64, hashlib, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

def fail(msg): print('BUILD BLOCKED: ' + msg, file=sys.stderr); sys.exit(1)

PATTERNS = [
    (r'sb_secret_[A-Za-z0-9_-]{8,}', 'Supabase Secret Key'),
    (r'-----BEGIN [A-Z ]*PRIVATE KEY-----', '私鑰'),
    (r'gh[pousr]_[A-Za-z0-9]{30,}', 'GitHub token'),
    (r'github_pat_[A-Za-z0-9_]{30,}', 'GitHub fine-grained token'),
    (r'AKIA[0-9A-Z]{16}', 'AWS access key'),
]
TEXT_FILES = ['index.html', 'sw.js', 'manifest.webmanifest', 'README.md', 'DEPLOYMENT.md']
ALLOWED_HOSTS = {'binduyoga-chikitsa.github.io', 'binduyoga.github.io'}
for f in TEXT_FILES:
    if not os.path.exists(f): continue
    t = open(f, encoding='utf-8').read()
    for pat, label in PATTERNS:
        for m in re.finditer(pat, t):
            fail(f'{f} 含有 {label}')
    # 只能出現兩個品牌網址，其他任何 *.github.io（例如個人網址）都擋下
    for m in re.finditer(r'[A-Za-z0-9-]+\.github\.io', t):
        if m.group(0).lower() not in ALLOWED_HOSTS: fail(f'{f} 含有非品牌網址')

html = open('index.html', encoding='utf-8', newline='').read()

# 分享網址只在 SHARE_URL 設定一次；畫面上的網址文字和 QR code 都由它產生（本機計算，不連網）
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import qr
m = re.search(r"var SHARE_URL='(https://[^']+)';", html)
if not m: fail('找不到 SHARE_URL')
share = m.group(1)
html = re.sub(r'(id="shareUrl">)[^<]*(<)', lambda x: x.group(1) + share.split('//')[1].rstrip('/') + x.group(2), html, count=1)
G, _mask = qr.encode(share, 3, 'M')
html, n = re.subn(r'(<svg viewBox="0 0 31 31" class="qr"[^>]*>\s*<rect width="31" height="31" fill="#fff"/>\s*<path d=")[^"]+(")',
                  lambda x: x.group(1) + qr.to_svg_path(G) + x.group(2), html, count=1)
if n != 1: fail('找不到 QR code')
scripts = re.findall(r'<script\b[^>]*>(.*?)</script>', html, re.S)
if len(scripts) != 1: fail('index.html 應該只有一段內嵌程式，實際 %d 段' % len(scripts))
h = "'sha256-" + base64.b64encode(hashlib.sha256(scripts[0].encode('utf-8')).digest()).decode() + "'"
new_html, n = re.subn(r"script-src '(sha256-[A-Za-z0-9+/=]+|unsafe-inline)'", 'script-src ' + h, html)
if n != 1: fail('找不到 CSP 的 script-src')
if new_html != open('index.html', encoding='utf-8', newline='').read():
    open('index.html', 'w', encoding='utf-8', newline='').write(new_html)

ver = hashlib.sha1()
for f in ['index.html', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'marcellus.woff2', 'tiro-devanagari.woff2']:
    ver.update(open(f, 'rb').read())
sw = open('sw.js', encoding='utf-8').read()
sw2 = re.sub(r"const VERSION = '[^']*';", "const VERSION = '%s';" % ver.hexdigest()[:12], sw)
if sw2 != sw: open('sw.js', 'w', encoding='utf-8', newline='\n').write(sw2)
print('ok: CSP', h[:22] + "…'", '| SW version', ver.hexdigest()[:12])
