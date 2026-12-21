#!/usr/bin/env python3
"""Check Feishu v5 case cards, category totals and traceability."""
import argparse
from collections import Counter
from pathlib import Path
import re
from qa_expectation import vague

CATEGORIES = dict(FN="功能用例", FM="表单校验", BV="边界值", EX="异常场景", UI="界面交互", SE="权限安全")
IDENT = r"(?:FN|FM|BV|EX|UI|SE|TC)-[A-Z0-9一-鿿]+-\d{3}"
CATEGORY = re.compile(r"^(?:[一二三四五六\d]+[、.． ]+)?(.+?)\s*[（(]([A-Z]{2})[）)]\s*[-—–:：]+\s*(\d+)\s*条\s*$")
def rows(body):
    for line in body.splitlines():
        if line.lstrip().startswith("|"):
            yield [x.strip().strip("*`").strip() for x in re.split(r"(?<!\\)\|",line.strip().strip("|"))]

def validate(path):
    text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8-sig"), flags=re.S)
    errors, ids, counts, sections = [], [], {}, {}
    links, priorities = {}, {}
    def refs(value):
        return set(re.findall(r"(?<![A-Za-z0-9_-])(?:REQ|RISK|AC|BR|US|PRD)[-_][A-Za-z0-9_.-]+", value, re.I))
    if re.search(r"^#\s", text, re.M):
        errors.append("正文不能含一级标题")
    parts = re.split(r"^##[ \t]+([^\n]+)\n?", text, flags=re.M)
    for heading, body in zip(parts[1::2], parts[2::2]):
        heading = heading.strip()
        if heading in sections:
            errors.append("重复章节 "+heading)
        sections[heading] = body
        cat = CATEGORY.fullmatch(heading)
        cards = re.split(r"^###[ \t]+([^\n]+)\n?", body, flags=re.M)
        if not cat:
            if re.search(r"^###[ \t]+(?:"+IDENT+")",body,re.M):
                errors.append("用例不在有效分类下 "+heading)
            continue
        name, prefix, declared = cat.groups()
        if prefix in counts or CATEGORIES.get(prefix)!=name.strip():
            errors.append("分类重复或前缀不匹配 "+heading)
        counts[prefix]=len(cards)//2
        if counts[prefix]!=int(declared):
            errors.append(f"{heading} 实际 {counts[prefix]} 条")
        for title, card in zip(cards[1::2],cards[2::2]):
            match=re.fullmatch("("+IDENT+r")\s+\S.*",title.strip())
            if not match:
                errors.append("编号或标题错误 "+title)
                continue
            cid=match[1]
            ids.append(cid)
            if cid.split("-")[0] not in (prefix,"TC"):
                errors.append(cid+" 分类不符")
            table=list(rows(card))
            attrs={r[0]:r[1] for r in table if len(r)==2}
            links[cid]=refs(attrs.get("追踪",""))
            priorities.setdefault(prefix,Counter())[attrs.get("优先级","")]+=1
            if not re.fullmatch("P[0-3]",attrs.get("优先级","")):
                errors.append(cid+" 优先级错误")
            for field in ("追踪","来源"):
                if attrs.get(field,"") in ("","-","无"):
                    errors.append(cid+" 缺少"+field)
            conditions=re.search(r"(?ms)^[ \t]*(?:\*\*)?前置条件(?:\*\*)?[：: ]*(.*?)(?=^\s*(?:\*\*步骤|\||---|\*\*备注)|\Z)",card)
            pre=attrs.get("前置条件") or (conditions[1] if conditions else "")
            if vague(re.sub(r"^\s*\d+[.、]\s*", "",pre)):
                errors.append(cid+" 前置条件不明确")
            step_rows=[r for r in table if r[0].isdigit()]
            if not any(len(r)==3 and "预期" in r[2] for r in table) or not step_rows:
                errors.append(cid+" 缺少步骤预期表")
            for i,row in enumerate(step_rows,1):
                if len(row)!=3 or row[0]!=str(i) or not row[1] or vague(row[2]):
                    errors.append(f"{cid} 第 {i} 步操作、序号或预期无效")
    for key in ("文档信息","覆盖地图","用例汇总","分类统计","追踪矩阵","执行建议"):
        if not sections.get(key,"").strip():
            errors.append("缺少章节内容 "+key)
    for key in CATEGORIES.keys()-counts.keys():
        errors.append("缺少分类或标题格式错误 "+key)
    if not ids:
        errors.append("没有用例卡片")
    for key,n in Counter(ids).items():
        if n>1:
            errors.append("重复用例 "+key)
    trace=set(re.findall(r"(?<![A-Za-z0-9-])"+IDENT+r"(?![A-Za-z0-9-])",sections.get("追踪矩阵","")))
    if trace!=set(ids):
        errors.append(f"追踪矩阵遗漏 {sorted(set(ids)-trace)}，多出 {sorted(trace-set(ids))}")
    mapped = {}
    for row in rows(sections.get("追踪矩阵","")):
        if len(row)>=2:
            for cid in re.findall(IDENT,row[1]):
                mapped.setdefault(cid,set()).update(refs(row[0]))
    for cid,expected in links.items():
        if expected and expected!=mapped.get(cid,set()):
            errors.append(cid+" 追踪矩阵的需求引用与卡片不符")
    for row in rows(sections.get("分类统计","")):
        key=re.split(r"[（(]",row[0])[0].strip()
        prefix=next((p for p,name in CATEGORIES.items() if name==key),None)
        if (prefix or key=="合计") and len(row)>=5:
            per_level=sum(priorities.values(),Counter()) if key=="合计" else priorities.get(prefix,Counter())
            for i,value in enumerate(row[2:6]):
                if value!=str(per_level[f"P{i}"]):
                    errors.append(f"分类统计 {key} P{i} 数量不符")
    totals={**{v:counts.get(k,0) for k,v in CATEGORIES.items()},"合计":len(ids),"总数":len(ids)}
    for section, column in [("用例汇总",1),("分类统计",1),("覆盖地图",2)]:
        for row in rows(sections.get(section,"")):
            key=re.split(r"[（(]",row[0])[0].strip()
            if key in totals and len(row)>column:
                n=re.fullmatch(r"(\d+)\s*(?:条)?",row[column])
                if (n and int(n[1])!=totals[key]) or (not n and section!="覆盖地图"):
                    errors.append(f"{section} {key} 应为 {totals[key]} 条")
    return errors,len(ids)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs="+",type=Path)
    failed=False
    for file in parser.parse_args().files:
        try:
            errors,count=validate(file)
        except (OSError,UnicodeError) as exc:
            errors,count=[str(exc)],0
        print(f"{file}  共 {count} 条  {len(errors)} 个问题")
        for error in errors:
            print("  "+error)
        failed |= bool(errors)
    raise SystemExit(int(failed))
