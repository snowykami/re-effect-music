"""生成月亮表面使用的 1024×1024 灰度线稿圣诞帽贴图（白底黑线，供 moon.glsl 采样）。"""
from pathlib import Path
import subprocess
import tempfile
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/christmas/moon-santa-hat.png"

SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">
  <rect width="1024" height="1024" fill="#ffffff"/>

  <!-- 轻微倾斜 6 度，让圣诞帽在圆月中更具灵动构图 -->
  <g transform="rotate(-6 512 512)" stroke="#000000" stroke-linecap="round" stroke-linejoin="round">

    <!-- 1. 帽身主体（优雅向右下方垂落的绒布尖帽） -->
    <path d="M 218 628
             C 242 455, 325 258, 468 206
             C 572 168, 675 220, 745 316
             C 786 372, 810 426, 822 468
             L 730 486
             C 708 422, 668 358, 608 336
             C 648 410, 682 496, 704 596
             Z"
          fill="#ffffff" stroke-width="14"/>

    <!-- 帽身内部绒布褶皱与层次线条 -->
    <path d="M 468 206 C 536 250, 588 308, 608 336" fill="none" stroke-width="9"/>
    <path d="M 594 332 C 542 340, 488 378, 444 438" fill="none" stroke-width="7"/>
    <path d="M 608 336 C 576 378, 548 446, 536 520" fill="none" stroke-width="6.5"/>
    <path d="M 326 420 C 378 398, 442 396, 494 416" fill="none" stroke-width="5.5"/>
    <path d="M 284 534 C 354 504, 446 496, 520 512" fill="none" stroke-width="5.5"/>
    <!-- 弯折处细密墨线影调 -->
    <path d="M 624 354 C 658 374, 686 404, 706 440" fill="none" stroke-width="5"/>
    <path d="M 642 384 C 668 402, 690 428, 708 456" fill="none" stroke-width="4.5"/>
    <path d="M 488 238 C 534 260, 572 290, 598 318" fill="none" stroke-width="4.5"/>
    <!-- 帽身点缀小星纹 -->
    <g fill="none" stroke-width="4.5">
      <path d="M 432 292 L 432 326 M 415 309 L 449 309 M 422 299 L 442 319 M 442 299 L 422 319"/>
      <path d="M 358 456 L 358 482 M 345 469 L 371 469"/>
      <path d="M 588 450 L 588 474 M 576 462 L 600 462"/>
    </g>

    <!-- 2. 右侧垂落的大蓬松绒球 -->
    <path d="M 792 446
             C 824 432, 868 448, 880 480
             C 906 498, 908 544, 884 568
             C 886 604, 850 632, 814 624
             C 782 642, 740 626, 730 594
             C 704 576, 702 532, 724 506
             C 722 470, 756 444, 792 446 Z"
          fill="#ffffff" stroke-width="13"/>
    <!-- 绒球内部蓬松毛簇笔触 -->
    <path d="M 760 492 C 782 478, 816 480, 838 498" fill="none" stroke-width="5.5"/>
    <path d="M 852 520 C 864 544, 854 576, 830 590" fill="none" stroke-width="5.5"/>
    <path d="M 796 594 C 768 594, 744 572, 744 544" fill="none" stroke-width="5.5"/>
    <path d="M 786 524 C 804 516, 824 526, 826 544" fill="none" stroke-width="4.5"/>

    <!-- 3. 底部蓬松云朵毛绒帽檐 -->
    <path d="M 184 698
             C 156 672, 162 622, 198 606
             C 214 576, 260 568, 294 584
             C 324 558, 378 556, 412 578
             C 448 554, 504 554, 540 578
             C 576 558, 628 564, 658 588
             C 694 576, 738 596, 746 632
             C 776 654, 772 706, 738 726
             C 720 758, 672 768, 636 752
             C 602 776, 546 778, 508 756
             C 470 780, 412 780, 374 756
             C 336 776, 282 772, 248 748
             C 212 758, 174 734, 184 698 Z"
          fill="#ffffff" stroke-width="14"/>

    <!-- 帽檐内部柔和毛绒弧线 -->
    <path d="M 224 648 C 248 632, 278 634, 298 648" fill="none" stroke-width="5.5"/>
    <path d="M 342 634 C 374 618, 410 622, 434 640" fill="none" stroke-width="5.5"/>
    <path d="M 484 636 C 516 620, 554 624, 578 642" fill="none" stroke-width="5.5"/>
    <path d="M 622 646 C 652 634, 684 640, 704 658" fill="none" stroke-width="5.5"/>
    <path d="M 264 712 C 294 726, 330 724, 354 708" fill="none" stroke-width="5"/>
    <path d="M 412 718 C 446 734, 486 732, 514 714" fill="none" stroke-width="5"/>
    <path d="M 564 716 C 598 730, 636 726, 662 708" fill="none" stroke-width="5"/>

    <!-- 4. 左侧帽檐点缀：锯齿冬青叶与三颗浆果 -->
    <!-- 左冬青叶 -->
    <path d="M 278 614
             C 242 598, 214 568, 198 526
             C 226 532, 248 524, 260 502
             C 272 528, 294 544, 316 550
             C 302 574, 294 596, 278 614 Z"
          fill="#ffffff" stroke-width="10"/>
    <path d="M 276 606 C 254 580, 232 556, 208 534" fill="none" stroke-width="5"/>
    <!-- 右冬青叶 -->
    <path d="M 294 616
             C 324 592, 356 574, 396 566
             C 380 590, 382 612, 398 630
             C 370 634, 344 642, 326 654
             C 314 636, 304 624, 294 616 Z"
          fill="#ffffff" stroke-width="10"/>
    <path d="M 302 618 C 330 604, 356 590, 384 576" fill="none" stroke-width="5"/>
    <!-- 三颗圆润浆果 -->
    <circle cx="282" cy="614" r="21" fill="#ffffff" stroke-width="10"/>
    <circle cx="314" cy="628" r="19" fill="#ffffff" stroke-width="10"/>
    <circle cx="284" cy="648" r="19" fill="#ffffff" stroke-width="10"/>
    <!-- 浆果高光点 -->
    <path d="M 274 606 A 9 9 0 0 1 286 604" fill="none" stroke-width="4.5"/>
    <path d="M 308 620 A 8 8 0 0 1 319 619" fill="none" stroke-width="4.5"/>
    <path d="M 277 641 A 8 8 0 0 1 288 639" fill="none" stroke-width="4.5"/>
  </g>

  <!-- 5. 月面四周精致四角星芒与微雪点缀（均在安全半径内） -->
  <g stroke="#000000" fill="#ffffff" stroke-linecap="round" stroke-linejoin="round">
    <!-- 左上主星芒 -->
    <path d="M 248 258 Q 252 296 290 300 Q 252 304 248 342 Q 244 304 206 300 Q 244 296 248 258 Z" stroke-width="8"/>
    <!-- 右上小星芒 -->
    <path d="M 758 214 Q 761 240 786 243 Q 761 246 758 272 Q 755 246 730 243 Q 755 240 758 214 Z" stroke-width="7"/>
    <!-- 底部柔和星芒 -->
    <path d="M 484 824 Q 486 846 508 848 Q 486 850 484 872 Q 482 850 460 848 Q 482 846 484 824 Z" stroke-width="7"/>
    <!-- 细腻小雪点 -->
    <circle cx="316" cy="222" r="8" fill="#000000" stroke="none"/>
    <circle cx="192" cy="408" r="7" fill="#000000" stroke="none"/>
    <circle cx="678" cy="180" r="7" fill="#000000" stroke="none"/>
    <circle cx="836" cy="340" r="8" fill="#000000" stroke="none"/>
    <circle cx="664" cy="816" r="7" fill="#000000" stroke="none"/>
    <circle cx="332" cy="818" r="6" fill="#000000" stroke="none"/>
  </g>
</svg>
"""


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        svg_path = Path(tmp) / "hat.svg"
        png_path = Path(tmp) / "hat.png"
        svg_path.write_text(SVG, encoding="utf-8")
        subprocess.run(
            ["rsvg-convert", "-w", "1024", "-h", "1024", str(svg_path), "-o", str(png_path)],
            check=True,
        )
        img = Image.open(png_path).convert("L")
        img.save(OUT)
    print(f"Generated {OUT} ({img.size}, mode={img.mode})")


if __name__ == "__main__":
    main()
