"""JoeZ EPUB Writer 啟動程式。

    python run_writer.py          開啟 Python 版視窗（EPUB 輸出、字型縮減、EPUBCheck）
    python run_writer.py --html   不開視窗，只啟動本機伺服器並開啟 HTML 版（預覽、文字整理、編輯）
"""
import sys


def _main() -> None:
    if "--html" in sys.argv[1:]:
        from joez_epub_writer.server import run_html_cli

        sys.exit(run_html_cli())
    from joez_epub_writer.gui import main

    main()


if __name__ == "__main__":
    _main()
