#!/usr/bin/env python3
"""선화(흑백 그림)에 지정한 점(seed)의 닫힌 영역을 색으로 채워 '색칠 예시' 이미지를 만든다.
사용: python3 tools/colorize.py in.png out.png seeds.json
seeds.json: [[x, y, "#RRGGBB"], ...]  (좌표는 1264px 기준)
  상자 채우기: [x0, y0, x1, y1, "#RRGGBB", 최소면적] → 점으로 칠하지 않은 영역 중 중심이 상자 안이고
  면적이 최소면적 이상인 것을 모두 칠함 (나무 줄기처럼 선이 많은 곳). 점 → 상자 순서로 적용."""
import json
import sys

import cv2
import numpy as np


def main(src, dst, seeds_path, close="1"):
    g = cv2.imread(src, cv2.IMREAD_GRAYSCALE)
    line = (g < 150).astype(np.uint8)
    line = cv2.dilate(line, np.ones((3, 3), np.uint8), iterations=int(close))  # 틈 메우기 (선이 열린 그림은 3)
    n, lab = cv2.connectedComponents((1 - line).astype(np.uint8), connectivity=4)
    out = np.full((*g.shape, 3), 255, np.uint8)
    s = g.shape[0] / 1264
    seeds = json.load(open(seeds_path))
    done = {0}

    def paint(k, col):
        rgb = [int(col[i:i + 2], 16) for i in (1, 3, 5)]
        out[lab == k] = rgb[::-1]
        done.add(k)

    for e in seeds:
        if len(e) == 3:
            k = lab[int(e[1] * s), int(e[0] * s)]
            if k:
                paint(k, e[2])
    boxes = [e for e in seeds if len(e) == 6]
    if boxes:
        _, _, st, cen = cv2.connectedComponentsWithStats((1 - line).astype(np.uint8), connectivity=4)
        for x0, y0, x1, y1, col, amin in boxes:
            for k in range(1, n):
                cx, cy = cen[k] / s
                if k not in done and st[k, 4] >= amin * s * s and x0 <= cx <= x1 and y0 <= cy <= y1:
                    paint(k, col)
    # 선을 굵혀 생긴 빈 틈은 가장 가까운 칠한 색으로 채움
    unknown = (lab == 0).astype(np.uint8)
    _, near = cv2.distanceTransformWithLabels(unknown, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    zy, zx = np.nonzero(unknown == 0)
    table = np.zeros((near.max() + 1, 3), np.uint8)
    table[near[zy, zx]] = out[zy, zx]
    out = table[near]
    # 선은 원본 그대로 덮어 씌움 (곱하기)
    res = (out.astype(np.float32) * (g[..., None].astype(np.float32) / 255)).astype(np.uint8)
    cv2.imwrite(dst, res)


if __name__ == "__main__":
    main(*sys.argv[1:5])
