from __future__ import annotations
import base64
import json
import os
from pathlib import Path
from .models import AssetItem, BookMeta, BuildOptions, Chapter, FixOptions, ProjectState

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
                "alt": c.alt,
                "img": {"name": c.img.name, "b64": base64.b64encode(c.img.data).decode("ascii")} if c.img else None,
            }
            for c in state.chapters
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
            img_raw = c.get("img")
            img = AssetItem(img_raw["name"], base64.b64decode(img_raw["b64"])) if img_raw else None
            chapters.append(
                Chapter(
                    id=c["id"],
                    kind=c.get("kind", "chapter"),
                    title=c.get("title", ""),
                    body=c.get("body", ""),
                    num=c.get("num"),
                    stem=c.get("stem", ""),
                    img=img,
                    alt=c.get("alt", ""),
                )
            )
        if not chapters:
            chapters = [Chapter(title="第1章")]
        return ProjectState(
            meta=meta,
            chapters=chapters,
            assets=assets,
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
