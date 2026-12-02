# tools/art/render.py が描き出した PNG を assets/art/ に置く(README の見出しは docs/hero.png、アイコンは assets/art/icon.png)。
# 使い方: python tools/art/pack.py <render.py の出力フォルダ> [--hero <blendkit の hero.py>]
#   ship・敵 4 種・wall → そのまま(画面の 2 倍の大きさ)
#   deep → そのまま(1032×720。遊ぶ場所の奥に薄く重ねる)
#   --hero を付けると、promo-hero.png / promo-icon.png から hero.py で見出しとアイコンを組む(字体は hero.py の側にある)
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "art"
C_PINK = "#FF5FC4"
BG = "#17113A,#070614"  # backdrop の上の色と外の色


def save(im, name):
    p = OUT / f"{name}.png"
    im.save(p, optimize=True)
    print(name, im.size, p.stat().st_size)


def main():
    src = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    for n in ("ship", "small", "fan", "pillar", "waller", "wall"):
        save(Image.open(src / f"{n}.png").convert("RGBA"), n)
    save(Image.open(src / "deep.png").convert("RGB"), "deep")
    if "--hero" in sys.argv:
        hero = sys.argv[sys.argv.index("--hero") + 1]
        py = sys.executable
        subprocess.run([py, hero, "hero", str(src / "promo-hero.png"), str(ROOT / "docs" / "hero.png"), "--title", "Key",
                        "--title2", "Blink", "--tag", "押したキーの場所へ、一瞬で跳ぶ", "--sub", "ブラウザで遊べる縦のシューティング",
                        "--accent", C_PINK, "--bg", BG], check=True)
        subprocess.run([py, hero, "icon", str(src / "promo-icon.png"), str(OUT / "icon.png"), "--accent", C_PINK, "--bg", BG,
                        "--size", "256"], check=True)
        print("hero", (ROOT / "docs" / "hero.png").stat().st_size, "icon", (OUT / "icon.png").stat().st_size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
