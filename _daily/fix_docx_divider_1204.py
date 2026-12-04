# -*- coding: utf-8 -*-
"""修正 项目问题与解决记录.docx 里上一版写错的「还原系数 ×2→×1」。

分压比 1:1 没变（上端从 5V 换 3V3 只改了中点电压），还原倍数必须仍为 ×2。
只改这两格的文字，保留原有字符格式（取第一个 run 的格式，其余 run 删除）。
"""
import docx

DOC = r'd:\DWGC\docs\项目问题与解决记录.docx'

REPL = {
    (0, 22, 3): (
        '上端改接 3V3，分压立即正常。接线表补「5V 引脚不能带载」结论、三条出路与排查口诀；'
        '把 VBAT_LOW_MV 4600→2900 列入待办 0。注意分压比仍是 1:1，'
        '还原系数**仍为 ×2**（上端由 5V 变 3V3 只改了中点电压 2.5 V→1.65 V，倍数不变）；'
        'M27 低电量阈值的「5V 直供」表述需随之重述。'
    ),
    (1, 8, 3): (
        'VBAT_LOW_MV 已改 2900，还原系数保持 ×2；v0.8 已在采样回调里接上告警判定'
        '（带 100 mV 回差，每秒打印 bat=x.xxV low=N）。重编上板后 bat= 应稳定在 3.3 V 附近、low=0；'
        'M27 的判据口径仍待重述。'
    ),
}


def set_cell_text(cell, text):
    """写入文本但保留格式：复用第一个 run 的字体属性。"""
    p = cell.paragraphs[0]
    if not p.runs:
        p.add_run(text)
        return
    first = p.runs[0]
    first.text = text
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)
    # 清掉 cell 里多余段落，避免残留空行
    for extra in cell.paragraphs[1:]:
        extra._element.getparent().remove(extra._element)


d = docx.Document(DOC)
for (ti, ri, ci), text in REPL.items():
    cell = d.tables[ti].rows[ri].cells[ci]
    print('BEFORE T%d R%d C%d: %r' % (ti, ri, ci, cell.text[:80]))
    set_cell_text(cell, text)
    print('AFTER  T%d R%d C%d: %r' % (ti, ri, ci, cell.text[:80]))

d.save(DOC)
print('saved', DOC)
