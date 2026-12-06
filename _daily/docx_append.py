# -*- coding: utf-8 -*-
"""DWGC 文档增量编辑工具：给每日自动更新提供确定的表格/段落操作入口。

保留原文档样式：追加行时克隆已有行的字体与段落格式，不新建风格。

用法：
  python docx_append.py list <docx>
  python docx_append.py addrow <docx> --table 1 --cells "a|b|c"
  python docx_append.py setcell <docx> --table 7 --row 3 --col 4 --text "已达标"
  python docx_append.py setpara <docx> --match "截至 2026 年 12 月" --text "新正文"
  python docx_append.py delrow <docx> --table 1 --row 5
"""
import argparse
import sys
from copy import deepcopy

from docx import Document


def short(s, n=28):
    s = (s or '').replace('\n', ' ').strip()
    return s[:n] if len(s) > n else s


def cmd_list(args):
    d = Document(args.docx)
    print('段落 %d，表格 %d' % (len(d.paragraphs), len(d.tables)))
    for i, t in enumerate(d.tables):
        head = ' | '.join(short(c.text, 14) for c in t.rows[0].cells)
        print('表%d  %d行x%d列  %s' % (i + 1, len(t.rows), len(t.columns), head))
        for j, r in enumerate(t.rows):
            print('    r%d: %s' % (j, ' | '.join(short(c.text, 14) for c in r.cells)))
        print()


def get_table(doc, idx):
    if idx < 1 or idx > len(doc.tables):
        raise SystemExit('表格序号越界：共 %d 张表' % len(doc.tables))
    return doc.tables[idx - 1]


def style_like(dst_cell, src_cell, text):
    """把 text 写进 dst_cell，并沿用 src_cell 首段的字体与段落格式。

    先取 src 的段落/run 引用再清空 dst——src 与 dst 是同一格时（setcell 的用法），
    若先删段落就会把格式模板一起删掉，改出来的格子会掉字体。
    """
    src_p = src_cell.paragraphs[0] if src_cell.paragraphs else None
    src_run = src_p.runs[0] if (src_p is not None and src_p.runs) else None
    for p in list(dst_cell.paragraphs):
        p._p.getparent().remove(p._p)
    p = dst_cell.add_paragraph()
    run = p.add_run(text)
    if src_p is not None and src_p._p.pPr is not None:
        p._p.insert(0, deepcopy(src_p._p.pPr))
    if src_run is not None and src_run._r.rPr is not None:
        run._r.insert(0, deepcopy(src_run._r.rPr))


def cmd_addrow(args):
    d = Document(args.docx)
    t = get_table(d, args.table)
    cells = [c.strip() for c in args.cells.split('|')]
    ncol = len(t.columns)
    if len(cells) != ncol:
        print('[WARN] 提供 %d 列，表有 %d 列，按表列数截断或补空' % (len(cells), ncol))
    cells = (cells + [''] * ncol)[:ncol]

    src = t.rows[args.after] if args.after is not None else t.rows[-1]
    if args.at is not None:
        # 克隆一行插到第 at 行之前（0 = 表头之后第一行之前）
        from docx.table import _Row
        new_tr = deepcopy(src._tr)
        t.rows[args.at]._tr.addprevious(new_tr)
        new = _Row(new_tr, t)
    else:
        new = t.add_row()
    for i, val in enumerate(cells):
        if i < len(new.cells):
            style_like(new.cells[i], src.cells[min(i, len(src.cells) - 1)], val)
    d.save(args.docx)
    print('[OK] 表%d %s 1 行，现 %d 行' % (args.table, '插入' if args.at is not None else '追加', len(t.rows)))


def cmd_setcell(args):
    d = Document(args.docx)
    t = get_table(d, args.table)
    row = t.rows[args.row]
    cell = row.cells[args.col]
    style_like(cell, cell, args.text)
    d.save(args.docx)
    print('[OK] 表%d r%d c%d 已改写' % (args.table, args.row, args.col))


def cmd_setpara(args):
    d = Document(args.docx)
    hits = 0
    for p in d.paragraphs:
        if args.match in p.text:
            if p.runs:
                p.runs[0].text = args.text
                for r in p.runs[1:]:
                    r.text = ''
            else:
                p.add_run(args.text)
            hits += 1
            if not args.all:
                break
    if hits == 0:
        raise SystemExit('[FAIL] 没有段落包含：%s' % args.match)
    d.save(args.docx)
    print('[OK] 改写 %d 处段落' % hits)


def cmd_delrow(args):
    d = Document(args.docx)
    t = get_table(d, args.table)
    row = t.rows[args.row]
    row._element.getparent().remove(row._element)
    d.save(args.docx)
    print('[OK] 表%d 删除 r%d，现 %d 行' % (args.table, args.row, len(t.rows)))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)

    p = sub.add_parser('list'); p.add_argument('docx'); p.set_defaults(func=cmd_list)

    p = sub.add_parser('addrow')
    p.add_argument('docx'); p.add_argument('--table', type=int, required=True)
    p.add_argument('--cells', required=True)
    p.add_argument('--after', type=int, default=None, help='克隆该行样式，默认末行')
    p.add_argument('--at', type=int, default=None, help='插到第 at 行之前；不给则追加到末尾')
    p.set_defaults(func=cmd_addrow)

    p = sub.add_parser('setcell')
    p.add_argument('docx'); p.add_argument('--table', type=int, required=True)
    p.add_argument('--row', type=int, required=True)
    p.add_argument('--col', type=int, required=True)
    p.add_argument('--text', required=True)
    p.set_defaults(func=cmd_setcell)

    p = sub.add_parser('setpara')
    p.add_argument('docx'); p.add_argument('--match', required=True)
    p.add_argument('--text', required=True)
    p.add_argument('--all', action='store_true')
    p.set_defaults(func=cmd_setpara)

    p = sub.add_parser('delrow')
    p.add_argument('docx'); p.add_argument('--table', type=int, required=True)
    p.add_argument('--row', type=int, required=True)
    p.set_defaults(func=cmd_delrow)

    args = ap.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
