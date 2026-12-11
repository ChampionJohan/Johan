#!/usr/bin/env python3
"""scenes.md 점검: 정답 단어가 이야기(Story)에 그대로 들어 있는지 확인.
사용: python3 tools/check_story.py world/england"""
import re, sys
bad = 0
for l in open(sys.argv[1].rstrip('/') + '/scenes.md'):
    if l.startswith('| ') and l.split('|')[1].strip().isdigit():
        c = [x.strip() for x in l.strip().strip('|').split('|')]
        a = re.sub(r'[!.?]', '', c[5]).lower()
        a = re.sub(r'^(a|an|the) ', '', a)
        st = c[6].lower()
        if a not in st and a.rstrip('s') not in st:
            print('정답 근거 없음 #%s: %s' % (c[0], c[5])); bad += 1
print('OK' if not bad else f'{bad}건 수정 필요')
