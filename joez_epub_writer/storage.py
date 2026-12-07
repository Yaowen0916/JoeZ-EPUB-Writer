from __future__ import annotations
import base64
import json
import os
from pathlib import Path
from .models import AssetItem, BookMeta, BuildOptions, Chapter, ChapterImage, FixOptions, PageItem, ProjectState

DEFAULT_STATE_PATH = Path.home() / ".joez_epub_writer_autosave.json"


def save_state(state: ProjectState, path: Path = DEFAULT_STATE_PATH) -> None:
    payload = {
        "meta": state.meta.__dict__,
        "opts": state.opts.__dict__,
        "fix": state.fix.__dict__,
        "terms": state.terms,
        "cur_id": state.cur_id,
        "theme_idx": state.theme_idx,
        "last_backup": state.last_backup,
        "assets": {
            k: {"name": v.name, "b64": base64.b64encode(v.data).decode("ascii")}
            for k, v in state.assets.items()
        },
        "chapters": [
            {
                "id": c.id,
                "kind": c.kind,
                "title": c.title,
                "body": c.body,
                "num": c.num,
                "stem": c.stem,
                "imgs": [
                    {"n": im.n, "name": im.name, "alt": im.alt, "cap": im.cap, "size": im.size,
                     "b64": base64.b64encode(im.data).decode("ascii")}
                    for im in c.imgs
                ],
            }
            for c in state.chapters
        ],
        "pages": [
            {"name": pg.name, "alt": pg.alt, "toc": pg.toc, "b64": base64.b64encode(pg.data).decode("ascii")}
            for pg in state.pages
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_state(path: Path = DEFAULT_STATE_PATH) -> ProjectState | None:
    if not path.exists():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        meta = BookMeta(**raw.get("meta", {}))
        opts = BuildOptions(**raw.get("opts", {}))
        fix = FixOptions(**raw.get("fix", {}))
        assets = {
            k: AssetItem(v["name"], base64.b64decode(v["b64"]))
            for k, v in raw.get("assets", {}).items()
        }
        chapters = []
        for c in raw.get("chapters", []):
            imgs = [
                ChapterImage(n=int(d.get("n", i + 1)), name=d["name"], data=base64.b64decode(d["b64"]),
                             alt=d.get("alt", ""), cap=d.get("cap", ""), size=d.get("size", "auto"))
                for i, d in enumerate(c.get("imgs", []))
            ]
            old = c.get("img")  # 舊版存檔：一章一圖
            if not imgs and old:
                imgs = [ChapterImage(n=1, name=old["name"], data=base64.b64decode(old["b64"]), alt=c.get("alt", ""))]
            chapters.append(
                Chapter(
                    id=c["id"],
                    kind=c.get("kind", "chapter"),
                    title=c.get("title", ""),
                    body=c.get("body", ""),
                    num=c.get("num"),
                    stem=c.get("stem", ""),
                    imgs=imgs,
                )
            )
        if not chapters:
            chapters = [Chapter(title="第1章")]
        return ProjectState(
            meta=meta,
            chapters=chapters,
            assets=assets,
            pages=[
                PageItem(name=d["name"], data=base64.b64decode(d["b64"]), alt=d.get("alt", ""), toc=d.get("toc", ""))
                for d in raw.get("pages", [])
            ],
            opts=opts,
            fix=fix,
            terms=raw.get("terms", ""),
            cur_id=raw.get("cur_id", chapters[0].id),
            theme_idx=raw.get("theme_idx", 0),
            last_backup=raw.get("last_backup", 0.0),
        )
    except Exception:
        return None


def clear_saved_state(path: Path = DEFAULT_STATE_PATH) -> None:
    if path.exists():
        os.remove(path)
