from __future__ import annotations
import os
import posixpath
import re
import shutil
import subprocess
import sys
from typing import List, Tuple
import xml.etree.ElementTree as ET

try:
    from .epub_builder import BuiltEpub, build_epub, image_dims, pb_size, used_chars
    from .models import ProjectState, marker_numbers, strip_markers
except ImportError:  # 單檔 / 平面資料夾執行時
    from epub_builder import BuiltEpub, build_epub, image_dims, pb_size, used_chars  # type: ignore
    from models import ProjectState, marker_numbers, strip_markers  # type: ignore


def isbn_valid(code: str) -> bool:
    if len(code) == 13:
        if not code.isdigit():
            return False
        total = sum(int(ch) * (3 if i % 2 else 1) for i, ch in enumerate(code))
        return total % 10 == 0
    if len(code) == 10:
        if "X" in code[:-1]:
            return False
        total = sum((10 if ch == "X" else int(ch)) * (10 - i) for i, ch in enumerate(code))
        return total % 11 == 0
    return False


def check_epub_spec(built: BuiltEpub) -> List[Tuple[str, str]]:
    issues: List[Tuple[str, str]] = []
    names = {n for n, _ in built.files}
    if built.files[0][0] != "mimetype" or built.files[0][1] != b"application/epub+zip":
        issues.append(("er", "mimetype 必須是第一個檔案，內容為 application/epub+zip"))

    opf = ET.fromstring(built.file_map["OEBPS/content.opf"])
    items = opf.findall(".//{*}item")
    ids = [it.attrib.get("id", "") for it in items]
    if len(set(ids)) != len(ids):
        issues.append(("er", "manifest 有重複的 id"))

    href_set = {"OEBPS/" + it.attrib.get("href", "") for it in items}
    for it in items:
        h = it.attrib.get("href", "")
        if "OEBPS/" + h not in names:
            issues.append(("er", f"manifest 指向不存在的檔案：{h}"))
    for n in names:
        if n.startswith("OEBPS/") and n != "OEBPS/content.opf" and n not in href_set:
            issues.append(("er", f"檔案沒有列入 manifest：{n}"))

    id_set = set(ids)
    for ir in opf.findall(".//{*}itemref"):
        ref = ir.attrib.get("idref", "")
        if ref not in id_set:
            issues.append(("er", f"spine 引用不存在的項目：{ref}"))

    if not any(re.search(r"(^|\s)nav(\s|$)", it.attrib.get("properties", "")) for it in items):
        issues.append(("er", "缺少 nav 導覽文件"))

    for tag in ("identifier", "title", "language"):
        el = opf.find(f".//{{http://purl.org/dc/elements/1.1/}}{tag}")
        if el is None or not (el.text or "").strip():
            issues.append(("er", f"書目缺少 dc:{tag}"))

    for name, raw in built.files:
        if not name.endswith((".xhtml", ".css")):
            continue
        base_dir = posixpath.dirname(name)
        txt = raw.decode("utf-8", errors="ignore")
        refs: List[str] = []
        if name.endswith(".css"):
            refs.extend(re.findall(r"url\('([^']+)'\)", txt))
        else:
            refs.extend(re.findall(r'(?:src|href)="([^"]+)"', txt))
        for u in refs:
            if re.match(r"^(#|data:|[a-z][a-z0-9+.-]*:)", u, re.I):
                continue
            target = posixpath.normpath(posixpath.join(base_dir, u.split("#")[0]))
            if target not in names:
                issues.append(("er", f"{name.replace('OEBPS/', '')} 引用了不存在的檔案：{u}"))
    return issues


def _page_list(nums: List[int]) -> str:
    return "、".join(str(n) for n in nums[:12]) + (f" …共 {len(nums)} 頁" if len(nums) > 12 else "")


def check_picture_book(state: ProjectState) -> List[Tuple[str, str]]:
    """繪本模式的專屬檢查：頁數、替代文字、檔案大小、圖片比例。"""
    res: List[Tuple[str, str]] = []
    pages = state.pages
    if not pages:
        return [("er", "繪本還沒有任何頁面（到「繪本頁面」加入圖片）")]
    pw, ph = pb_size(state)
    no_alt: List[int] = []
    big: List[int] = []
    odd: List[int] = []
    for i, pg in enumerate(pages, 1):
        if not (pg.alt or "").strip():
            no_alt.append(i)
        if len(pg.data) > 3_000_000:
            big.append(i)
        d = image_dims(pg.data)
        if d and d[1] and abs(d[0] / d[1] - pw / ph) / (pw / ph) > 0.02:
            odd.append(i)
    cov = "（另有封面）" if "cover" in state.assets else ""
    res.append(("ok", f"繪本共 {len(pages)} 頁{cov}；頁面尺寸 {pw}×{ph}，{'右翻' if state.meta.pb_dir == 'rtl' else '左翻'}"))
    if no_alt:
        res.append(("wn", f"第 {_page_list(no_alt)} 頁沒有替代文字。文字畫在圖裡時，請把該頁文字填進替代文字，視障讀者才讀得到"))
    if big:
        res.append(("wn", f"第 {_page_list(big)} 頁圖片超過 3 MB，偏大；建議壓縮，以免 EPUB 檔案過大"))
    if odd:
        res.append(("wn", f"第 {_page_list(odd)} 頁圖片比例和頁面尺寸（{pw}×{ph}）不同，會依「圖片填滿方式」留邊或裁切"))
    return res


def run_full_check(state: ProjectState) -> Tuple[List[Tuple[str, str]], int]:
    results: List[Tuple[str, str]] = []
    m = state.meta
    if not m.title.strip():
        results.append(("er", "尚未填寫書名"))
    else:
        results.append(("ok", f"書名：{m.title}"))

    ci = re.sub(r"[^0-9X]", "", (m.isbn or "").upper())
    if not ci:
        results.append(("wn", "ISBN 尚未填寫（版權頁會顯示「待取得ISBN後補上」）"))
    elif len(ci) not in (10, 13):
        results.append(("er", "ISBN 位數不正確（應為 10 或 13 碼）"))
    elif not isbn_valid(ci):
        results.append(("er", f"ISBN 檢查碼不正確，請核對最後一碼（{m.isbn}）"))
    else:
        results.append(("ok", "ISBN 位數與檢查碼正確"))
        if len(ci) == 13 and not ci.startswith(("978", "979")):
            results.append(("wn", "13 碼 ISBN 通常以 978 或 979 開頭，請再確認"))

    if "cover" not in state.assets:
        results.append(("wn", "沒有封面圖"))
    if not (m.summary or "").strip():
        results.append(("wn", "沒有故事簡介"))
    pb = state.meta.picture_book
    if not pb and "fontR" not in state.assets and "fontB" not in state.assets:
        results.append(("wn", "沒有內嵌字型，將使用閱讀器預設字型"))

    if pb:
        results.extend(check_picture_book(state))
    else:
        for idx, ch in enumerate(state.chapters, 1):
            nm = f"第 {idx} 章「{ch.title}」"
            ms = marker_numbers(ch.body)
            ids = {im.n for im in ch.imgs}
            if not strip_markers(ch.body).strip() and not ch.imgs:
                results.append(("wn", f"{nm}沒有內容"))
            if not (ch.title or "").strip():
                results.append(("wn", f"第 {idx} 章沒有標題"))
            for im in ch.imgs:
                if not (im.alt or "").strip():
                    results.append(("wn", f"{nm}的圖{im.n}沒有替代文字，將視為裝飾圖"))
                if len(im.data) > 3_000_000:
                    results.append(("wn", f"{nm}的圖{im.n}檔案 {len(im.data) / 1048576:.1f} MB，偏大；建議壓縮，以免 EPUB 檔案過大"))
            for n in sorted({n for n in ms if ms.count(n) > 1}):
                results.append(("wn", f"{nm}內文有重複的 [[圖{n}]]，只有第一個會生效"))
            for n in sorted({n for n in ms if n not in ids}):
                results.append(("wn", f"{nm}內文有 [[圖{n}]]，但這章沒有圖{n}，這個標記會被忽略"))
            unplaced = [im for im in ch.imgs if im.n not in ms]
            if unplaced and len(unplaced) < len(ch.imgs):
                results.append(("wn", f"{nm}有 {len(unplaced)} 張圖沒有指定位置，會依序放在章末"))
        titles = [c.title for c in state.chapters]
        if len(set(titles)) < len(titles):
            results.append(("wn", "有重複的章節標題"))
        allimgs = [im for c in state.chapters for im in c.imgs]
        if allimgs:
            results.append(("ok", f"插圖共 {len(allimgs)} 張（其中滿版 {sum(1 for im in allimgs if im.size == 'full')} 張）"))

    for mode in (("pb",) if pb else ("hor", "ver")):
        tag = "繪本" if mode == "pb" else ("直版" if mode == "ver" else "橫版")
        built = build_epub(state, mode)
        for w in built.warnings:
            results.append(("wn", f"[{tag}] {w}"))
        bad = 0
        for name, raw in built.files:
            if name.endswith((".xhtml", ".opf", ".ncx")):
                try:
                    ET.fromstring(raw)
                except ET.ParseError as exc:
                    bad += 1
                    results.append(("er", f"[{tag}] {name} 不是合法 XML：{exc}"))
        if bad == 0:
            results.append(("ok", f"{tag}：所有 XHTML / OPF / NCX 結構檢查通過"))
        for level, msg in check_epub_spec(built):
            results.append((level, f"[{tag}] {msg}"))

    return results, len(used_chars(state))


def find_epubcheck_jar(saved: str = "") -> str:
    """依序尋找 epubcheck.jar：已儲存路徑 → 程式資料夾 → 目前工作目錄 → 常見下載位置。"""
    here = os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0] else __file__))
    cands = [saved, os.path.join(here, "epubcheck.jar"), os.path.join(os.getcwd(), "epubcheck.jar")]
    home = os.path.expanduser("~")
    for sub in ("Downloads", "Desktop", "Documents", "."):
        base = os.path.join(home, sub)
        cands.append(os.path.join(base, "epubcheck.jar"))
        if os.path.isdir(base):
            try:
                for d in sorted(os.listdir(base), reverse=True):
                    if d.lower().startswith("epubcheck"):
                        cands.append(os.path.join(base, d, "epubcheck.jar"))
            except OSError:
                pass
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return ""


def run_epubcheck_cli(epub_path: str, jar_path: str = "epubcheck.jar") -> str:
    if not shutil.which("java"):
        return "找不到 java 指令，請先安裝 Java 11 以上版本。"
    if not os.path.isfile(jar_path):
        return f"找不到 epubcheck.jar：{jar_path}"
    flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW，避免 --noconsole 打包後跳出黑視窗
    proc = subprocess.run(
        ["java", "-jar", jar_path, epub_path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=flags,
    )
    return (proc.stdout + "\n" + proc.stderr).strip()


def summarize_epubcheck(output: str) -> str:
    """從 EPUBCheck 輸出擷取一行結論。"""
    m = re.search(r"Messages:\s*(\d+) fatals? / (\d+) errors? / (\d+) warnings?", output)
    if not m:
        return "無法解析 EPUBCheck 輸出，請檢視完整訊息"
    fatal, err, warn = (int(x) for x in m.groups())
    if fatal == 0 and err == 0 and warn == 0:
        return "✔ 0 errors / 0 warnings，可以上架"
    tag = "✖" if fatal or err else "⚠"
    return f"{tag} {fatal} fatals / {err} errors / {warn} warnings"


def app_dir() -> str:
    """程式所在資料夾（打包成 exe 時是 exe 所在位置）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0] else __file__))


def find_local_epubcheck(folder: str = "") -> str:
    """找 epubcheck.jar。搜尋順序：工作資料夾的 tools/ → 工作資料夾本身 → 程式資料夾 → 目前工作目錄；
    每個位置都會看 epubcheck.jar 本身，以及其下名稱以 epubcheck 開頭的子資料夾（解壓縮出來的 epubcheck-5.x.x）。
    找不到回傳空字串。"""
    bases: List[str] = []
    if folder:
        bases += [os.path.join(folder, "tools"), folder]
    bases += [os.path.join(app_dir(), "tools"), app_dir(), os.getcwd()]
    seen: List[str] = []
    for base in bases:
        if base in seen or not os.path.isdir(base):
            continue
        seen.append(base)
        direct = os.path.join(base, "epubcheck.jar")
        if os.path.isfile(direct):
            return direct
        try:
            for d in sorted(os.listdir(base), reverse=True):
                cand = os.path.join(base, d, "epubcheck.jar")
                if d.lower().startswith("epubcheck") and os.path.isfile(cand):
                    return cand
        except OSError:
            pass
    return ""
