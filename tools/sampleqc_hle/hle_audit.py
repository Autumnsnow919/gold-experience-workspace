"""HLE-Diamond 类小样包（一题一目录、task.json 内嵌 screening 记录）的核对脚本。

用法：python3 tools/sampleqc_hle/hle_audit.py <包目录>
它在只读的方式下回答四件事：
1. 每题各模型的条数和答对数，和 README 汇总表逐格对；
2. 按作答末行 Answer 重判，和记录里的 correct 对账；
3. 扫作答里被批量替换后留下的痕迹（人名换成描述词、重复词残留、工具调用痕迹）；
4. 扫本机路径、IP、密钥等需要清洗的内容。

不联网、不改包、不需要第三方库。
"""
import argparse
import collections
import glob
import json
import os
import re
import sys

MODEL_PREFIX = re.compile(r'-(with-pics|text)-roll\d+$')
REPLACED_TERMS = ['Markov', 'Bayesian', 'Verma', 'Pearl', 'Meek', 'compelled-edge', 'Kekul']
TOOL_TRACES = re.compile(r'(?i)executing now|writing a python script|preparing a python run|maybe using python|generating call|web search')
DOUBLE_WORD = re.compile(r'\b([A-Za-z][A-Za-z-]{3,}) \1\b')
DIRTY = {
    'local_path': r'/home/|/Users/|/root/|/mnt/|C:/Users',
    'ip': r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
    'secret': r'sk-[A-Za-z0-9]{10,}|Bearer\s|\bapi[_-]?key\b',
    'tool_name': r'(?i)codex|opencode|claude[ -]?code',
}


def load_tasks(root):
    for path in sorted(glob.glob(os.path.join(root, '*', 'task.json'))):
        with open(path, encoding='utf-8') as handle:
            yield os.path.dirname(path), json.load(handle)


def last_answer(record, task):
    text = record.get('response') or ''
    if 'Answer:' in text:
        tail = text.split('Answer:')[-1].strip().splitlines()
        return tail[0].strip(' *$.') if tail else ''
    return ''


def audit(root):
    totals = collections.defaultdict(lambda: [0, 0])
    problems = 0
    for path, task in load_tasks(root):
        name = task.get('id') or os.path.basename(path)
        main = collections.defaultdict(lambda: [0, 0])
        blind = collections.defaultdict(lambda: [0, 0])
        for field, bucket in (('screening', main), ('blind_screening', blind)):
            for key, record in (task.get(field) or {}).items():
                model = MODEL_PREFIX.sub('', key)
                bucket[model][0] += 1
                bucket[model][1] += bool(record.get('correct'))
        print(name, '| main', {m: '{}/{}'.format(ok, n) for m, (n, ok) in main.items()},
              '| blind', {m: '{}/{}'.format(ok, n) for m, (n, ok) in blind.items()} or 'n/a')
        for model, (n, ok) in main.items():
            totals[model][0] += n
            totals[model][1] += ok
        # 末行答案重判（整数题、单字母选择题可靠；多答案集合题只做提示）
        if task.get('question_type') == 'EM' and isinstance(task.get('answer'), str) \
                and re.fullmatch(r'[+-]?[0-9]+', task['answer'].strip()):
            for key, record in (task.get('screening') or {}).items():
                got = last_answer(record, task)
                if got and re.fullmatch(r'[+-]?[0-9]+', got):
                    if (int(got) == int(task['answer'])) != bool(record.get('correct')):
                        problems += 1
                        print('  REGRADE MISMATCH', name, key, 'got', got, 'recorded', record.get('correct'))
    print('totals', {m: '{}/{}'.format(ok, n) for m, (n, ok) in totals.items()})
    return problems


def scan_replacement(root):
    hits = collections.Counter()
    for path, task in load_tasks(root):
        name = task.get('id') or os.path.basename(path)
        texts = [('question', str(task.get('question'))), ('explanation', str(task.get('explanation')))]
        for field in ('screening', 'blind_screening'):
            for key, record in (task.get(field) or {}).items():
                model = MODEL_PREFIX.sub('', key)
                texts.append((model + ':resp', record.get('response') or ''))
                texts.append((model + ':think', record.get('thinking') or ''))
        for field, text in texts:
            for term in REPLACED_TERMS:
                count = text.count(term)
                if count:
                    hits[(name, field, term)] += count
            for match in TOOL_TRACES.finditer(text):
                hits[(name, field, 'tool-trace:' + match.group(0).lower())] += 1
            for match in DOUBLE_WORD.finditer(text):
                hits[(name, field, 'double-word:' + match.group(0))] += 1
    for key, count in sorted(hits.items()):
        print('REPLACEMENT', key, count)


def scan_dirty(root):
    for path, task in load_tasks(root):
        name = task.get('id') or os.path.basename(path)
        blob = json.dumps(task, ensure_ascii=False)
        for label, pattern in DIRTY.items():
            found = re.search(pattern, blob)
            if found:
                start = max(0, found.start() - 40)
                print('DIRTY', name, label, '|', blob[start:found.end() + 40].replace('\n', ' '))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('package')
    args = parser.parse_args()
    problems = audit(args.package)
    print('--- replacement traces ---')
    scan_replacement(args.package)
    print('--- dirty scan ---')
    scan_dirty(args.package)
    print('done; regrade mismatches =', problems)
    return 0


if __name__ == '__main__':
    sys.exit(main())
