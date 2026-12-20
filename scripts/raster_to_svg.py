#!/usr/bin/env python3
"""Convert a CLD raster (dark strokes on a light background) to plotter-friendly SVG.

This is a post-processing tool. It does not alter the C++ CLD algorithm.
"""
from __future__ import annotations

import argparse
import math
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.morphology import skeletonize


def load_ink(path: str, threshold: int, invert: bool) -> np.ndarray:
    image = Image.open(path).convert("L")
    pixels = np.asarray(image)
    return pixels > threshold if invert else pixels < threshold


def remove_small_components(mask: np.ndarray, min_area: int) -> np.ndarray:
    labels, count = ndimage.label(mask, structure=np.ones((3, 3), dtype=np.uint8))
    if count == 0:
        return mask
    sizes = np.bincount(labels.ravel())
    keep = sizes >= min_area
    keep[0] = False
    return keep[labels]


def neighbours(point, pixels):
    y, x = point
    h, w = pixels.shape
    found = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if not (dx or dy):
                continue
            yy, xx = y + dy, x + dx
            if 0 <= yy < h and 0 <= xx < w and pixels[yy, xx]:
                # Avoid redundant diagonal edges when an orthogonal bridge exists.
                if dx and dy and (pixels[y, xx] or pixels[yy, x]):
                    continue
                found.append((yy, xx))
    return found


def simplify(points, tolerance):
    if len(points) <= 2 or tolerance <= 0:
        return points
    a = np.asarray(points[0], dtype=float)
    b = np.asarray(points[-1], dtype=float)
    line = b - a
    denom = float(np.dot(line, line))
    middle = np.asarray(points[1:-1], dtype=float)
    if not len(middle):
        return points
    if denom == 0:
        distances = np.linalg.norm(middle - a, axis=1)
    else:
        t = np.clip(((middle - a) @ line) / denom, 0, 1)
        projection = a + t[:, None] * line
        distances = np.linalg.norm(middle - projection, axis=1)
    index = int(np.argmax(distances))
    if distances[index] <= tolerance:
        return [points[0], points[-1]]
    split = index + 1
    return simplify(points[: split + 1], tolerance)[:-1] + simplify(points[split:], tolerance)


def trace_paths(skeleton: np.ndarray, min_length: float, tolerance: float):
    coords = list(map(tuple, np.argwhere(skeleton)))
    pixel_set = set(coords)
    graph = {p: neighbours(p, skeleton) for p in coords}
    visited = set()

    def edge(a, b):
        return (a, b) if a < b else (b, a)

    paths = []

    # Start at endpoints and junctions; these split the skeleton into unambiguous chains.
    starts = [p for p in coords if len(graph[p]) != 2]
    for start in starts:
        for nxt in graph[start]:
            if edge(start, nxt) in visited:
                continue
            chain = [start, nxt]
            visited.add(edge(start, nxt))
            previous, current = start, nxt
            while len(graph[current]) == 2:
                candidate = graph[current][0] if graph[current][1] == previous else graph[current][1]
                e = edge(current, candidate)
                if e in visited:
                    break
                chain.append(candidate)
                visited.add(e)
                previous, current = current, candidate
            length = sum(math.dist(a, b) for a, b in zip(chain, chain[1:]))
            if length >= min_length:
                paths.append(simplify([(x, y) for y, x in chain], tolerance))

    # Remaining edges belong to closed loops (all pixels have degree two).
    for start in coords:
        for nxt in graph[start]:
            if edge(start, nxt) in visited:
                continue
            chain = [start, nxt]
            visited.add(edge(start, nxt))
            previous, current = start, nxt
            while current != start:
                candidates = [p for p in graph[current] if p != previous]
                if not candidates:
                    break
                candidate = candidates[0]
                e = edge(current, candidate)
                if e in visited:
                    break
                chain.append(candidate)
                visited.add(e)
                previous, current = current, candidate
            length = sum(math.dist(a, b) for a, b in zip(chain, chain[1:]))
            if length >= min_length:
                paths.append(simplify([(x, y) for y, x in chain], tolerance))
    return paths


def order_paths(paths):
    """Greedy endpoint ordering to reduce non-drawing travel between strokes."""
    remaining = list(paths)
    ordered = []
    cursor = (0.0, 0.0)
    while remaining:
        best = None
        best_reverse = False
        best_distance = float("inf")
        for i, path in enumerate(remaining):
            for reverse in (False, True):
                endpoint = path[-1] if reverse else path[0]
                distance = math.dist(cursor, endpoint)
                if distance < best_distance:
                    best, best_reverse, best_distance = i, reverse, distance
        path = remaining.pop(best)
        if best_reverse:
            path = list(reversed(path))
        ordered.append(path)
        cursor = path[-1]
    return ordered


def write_svg(paths, width, height, output, stroke_width):
    body = []
    for path in paths:
        if len(path) < 2:
            continue
        commands = [f"M {path[0][0]:.2f},{path[0][1]:.2f}"]
        commands.extend(f"L {x:.2f},{y:.2f}" for x, y in path[1:])
        body.append(f'<path d="{" ".join(commands)}"/>')
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n'
        f'<g fill="none" stroke="#000" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round">\n'
        + "\n".join(body)
        + "\n</g>\n</svg>\n"
    )
    Path(output).write_text(svg, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="CLD raster image")
    parser.add_argument("output", help="destination SVG")
    parser.add_argument("--threshold", type=int, default=180, help="grayscale ink threshold (default: 180)")
    parser.add_argument("--invert", action="store_true", help="treat bright pixels as ink")
    parser.add_argument("--min-area", type=int, default=3, help="discard components smaller than this pixel area")
    parser.add_argument("--min-length", type=float, default=4.0, help="discard traced strokes shorter than this many pixels")
    parser.add_argument("--simplify", type=float, default=0.6, help="RDP tolerance in pixels; 0 disables simplification")
    parser.add_argument("--stroke-width", type=float, default=1.0, help="SVG stroke width in viewBox units")
    args = parser.parse_args()

    if not 0 <= args.threshold <= 255:
        parser.error("--threshold must be between 0 and 255")
    if args.min_area < 1 or args.min_length < 0 or args.simplify < 0 or args.stroke_width <= 0:
        parser.error("cleanup values must be non-negative and stroke width must be positive")

    mask = load_ink(args.input, args.threshold, args.invert)
    mask = remove_small_components(mask, args.min_area)
    skeleton = skeletonize(mask)
    paths = order_paths(trace_paths(skeleton, args.min_length, args.simplify))
    if not paths:
        parser.error("no strokes remain; check threshold and cleanup settings")
    height, width = mask.shape
    write_svg(paths, width, height, args.output, args.stroke_width)
    print(f"Wrote {args.output}: {len(paths)} paths from {int(skeleton.sum())} skeleton pixels")


if __name__ == "__main__":
    main()
