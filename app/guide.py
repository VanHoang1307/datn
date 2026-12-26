"""Điều hướng người lái tới chỗ trống.

Bãi đỗ được mô hình hoá thành đồ thị đường đi trên khung hình camera (data/duong_di_pucpr.json):
nút là điểm giao của các làn xe, cạnh là đoạn đường xe chạy được, mỗi hàng ô gắn với làn xe đi vào
hàng đó. Với mỗi ô đang trống (theo kết quả YOLOv8m mới nhất), độ dài đường đi từ cổng tới ô bằng:

    Dijkstra(cổng -> đầu làn) + đoạn trên làn tới điểm chiếu của tâm ô + đoạn từ làn vào tâm ô

Hệ thống gợi ý ô có đường đi ngắn nhất, trả về đường đi (để vẽ trên sơ đồ) và các bước chỉ đường
bằng lời. Ô vừa gợi ý được giữ chỗ GUIDE_HOLD_MINUTES phút để xe sau không bị gợi ý trùng ô.
"""
from __future__ import annotations

import heapq
import json
import math
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import GUIDE_AREA_CODE, GUIDE_GRAPH_PATH, GUIDE_HOLD_MINUTES
from .models import Camera, DetectionRun, GateEvent, ParkingArea, ParkingSlot, SlotSuggestion

Point = tuple[float, float]
FALLBACK = {"frame": [1280, 720], "entrance": "CONG", "entrance_label": "Cổng",
            "nodes": {"CONG": [0.5, 1.0]}, "edges": [], "rows": {}}


@lru_cache(maxsize=4)
def _load(path: str) -> dict:
    file = Path(path)
    return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else FALLBACK


def load_graph(path: Path | None = None) -> dict:
    return _load(str(path or GUIDE_GRAPH_PATH))


def row_of(code: str) -> str:
    return code.rstrip("0123456789")


def centroid(polygon: list) -> Point:
    return sum(p[0] for p in polygon) / len(polygon), sum(p[1] for p in polygon) / len(polygon)


class Router:
    """Tìm đường trên đồ thị bãi đỗ. Khoảng cách tính bằng điểm ảnh của khung hình camera."""

    def __init__(self, graph: dict):
        self.graph = graph
        self.w, self.h = graph["frame"]
        self.nodes: dict[str, Point] = {k: tuple(v) for k, v in graph["nodes"].items()}
        self.entrance = graph["entrance"]
        self.adj: dict[str, list[tuple[str, float, str]]] = {k: [] for k in self.nodes}
        self.edge_name: dict[frozenset, str] = {}
        for a, b, name in graph["edges"]:
            d = self.dist(self.nodes[a], self.nodes[b])
            self.adj[a].append((b, d, name))
            self.adj[b].append((a, d, name))
            self.edge_name[frozenset((a, b))] = name
        self.cost, self.prev = self._dijkstra(self.entrance)

    def dist(self, p: Point, q: Point) -> float:
        return math.hypot((p[0] - q[0]) * self.w, (p[1] - q[1]) * self.h)

    def _dijkstra(self, start: str):
        cost = {start: 0.0}
        prev: dict[str, str] = {}
        heap = [(0.0, start)]
        while heap:
            c, node = heapq.heappop(heap)
            if c > cost.get(node, math.inf):
                continue
            for nxt, d, _ in self.adj[node]:
                if c + d < cost.get(nxt, math.inf):
                    cost[nxt], prev[nxt] = c + d, node
                    heapq.heappush(heap, (c + d, nxt))
        return cost, prev

    def path_to(self, node: str) -> list[str]:
        path = [node]
        while path[-1] != self.entrance:
            path.append(self.prev[path[-1]])
        return path[::-1]

    def project(self, p: Point, a: Point, b: Point) -> Point:
        ax, ay, bx, by = a[0] * self.w, a[1] * self.h, b[0] * self.w, b[1] * self.h
        px, py = p[0] * self.w, p[1] * self.h
        length2 = (bx - ax) ** 2 + (by - ay) ** 2 or 1.0
        t = max(0.0, min(1.0, ((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / length2))
        return ((ax + t * (bx - ax)) / self.w, (ay + t * (by - ay)) / self.h)

    def route(self, code: str, polygon: list) -> tuple[float, list[Point], list[str]]:
        """(độ dài, các điểm đường đi, tên các cạnh đã đi) từ cổng tới ô `code`."""
        target = centroid(polygon)
        lane = self.graph["rows"].get(row_of(code))
        start = self.nodes[self.entrance]
        if not lane or any(n not in self.cost for n in lane):
            return self.dist(start, target), [start, target], []  # không có làn: đường thẳng
        a, b = lane
        foot = self.project(target, self.nodes[a], self.nodes[b])
        lane_name = self.edge_name.get(frozenset(lane), "làn xe")
        best = None
        for node in (a, b):
            total = self.cost[node] + self.dist(self.nodes[node], foot) + self.dist(foot, target)
            if best is None or total < best[0]:
                best = (total, node)
        total, node = best
        nodes = self.path_to(node)
        names = [self.edge_name[frozenset(p)] for p in zip(nodes, nodes[1:])]
        points = [self.nodes[n] for n in nodes]
        if self.dist(self.nodes[node], foot) >= 1:  # ô nằm ngay đầu làn thì không đi thêm trên làn
            names.append(lane_name)
            points.append(foot)
        return total, points + [target], names


def turn(p: Point, q: Point, r: Point, w: float, h: float) -> str:
    """Hướng rẽ tại q khi đi p -> q -> r (toạ độ ảnh, trục y hướng xuống)."""
    v1 = ((q[0] - p[0]) * w, (q[1] - p[1]) * h)
    v2 = ((r[0] - q[0]) * w, (r[1] - q[1]) * h)
    cross = v1[0] * v2[1] - v1[1] * v2[0]
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    angle = math.degrees(math.atan2(abs(cross), dot))
    if angle < 30:
        return "straight"
    return "right" if cross > 0 else "left"


TURN_TEXT = {"straight": "Đi thẳng", "right": "Rẽ phải", "left": "Rẽ trái"}


def turns_along(router: Router, points: list[Point], names: list[str]) -> tuple[list[str], list[str]]:
    """Chỉ đường theo các đoạn đã đi: đoạn i là points[i] -> points[i+1], tên names[i].

    Trả về các bước bằng lời và chuỗi hướng rẽ (để vẽ mũi tên trên bảng chỉ dẫn).
    """
    label = router.graph.get("entrance_label", "cổng").lower()
    steps, turns = [f"Từ {label} đi theo {names[0]}"], ["straight"]
    for i in range(1, len(names)):
        if names[i] != names[i - 1]:
            t = turn(points[i - 1], points[i], points[i + 1], router.w, router.h)
            steps.append(f"{TURN_TEXT[t]} vào {names[i]}")
            turns.append(t)
    return steps, turns


def directions(router: Router, points: list[Point], names: list[str], code: str) -> list[str]:
    """Các bước chỉ đường từ cổng tới ô `code` (points kết thúc bằng tâm ô, không có tên đoạn)."""
    if not names:
        return [f"Từ {router.graph.get('entrance_label', 'cổng').lower()} đi thẳng tới ô {code}"]
    steps, _ = turns_along(router, points[:-1], names)
    side = turn(points[-3], points[-2], points[-1], router.w, router.h) if len(points) >= 3 else "straight"
    steps.append(f"Ô {code} ở bên {'phải' if side == 'right' else 'trái' if side == 'left' else 'phía trước'}"
                 f" (hàng {row_of(code)})")
    return steps


def guide_area(db: Session) -> ParkingArea | None:
    return (db.scalar(select(ParkingArea).where(ParkingArea.code == GUIDE_AREA_CODE))
            or db.scalar(select(ParkingArea).order_by(ParkingArea.id)))


def held_slot_ids(db: Session, area_id: int, now: datetime | None = None) -> set[int]:
    since = (now or datetime.now()) - timedelta(minutes=GUIDE_HOLD_MINUTES)
    return set(db.scalars(select(SlotSuggestion.slot_id).where(
        SlotSuggestion.area_id == area_id, SlotSuggestion.created_at >= since)))


def plan(db: Session, area: ParkingArea, exclude: set[int] = frozenset()) -> list[tuple[float, ParkingSlot, list, list]]:
    """Mọi ô trống (trừ ô đang giữ chỗ) kèm độ dài đường đi, sắp xếp từ gần tới xa."""
    router = Router(load_graph())
    slots = db.scalars(select(ParkingSlot).where(
        ParkingSlot.area_id == area.id, ParkingSlot.is_active.is_(True),
        ParkingSlot.current_status == "free")).all()
    ranked = []
    for s in slots:
        if s.id in exclude:
            continue
        total, points, names = router.route(s.code, s.polygon)
        ranked.append((total, s, points, names))
    ranked.sort(key=lambda x: (x[0], x[1].code))
    return ranked


def suggest(db: Session, gate_event: GateEvent | None = None, now: datetime | None = None) -> SlotSuggestion | None:
    """Gợi ý ô trống gần nhất cho một xe vào (chưa commit). None khi bãi hết chỗ trống."""
    area = guide_area(db)
    if area is None:
        return None
    ranked = plan(db, area, held_slot_ids(db, area.id, now))
    if not ranked:
        return None
    total, slot, points, names = ranked[0]
    steps = directions(Router(load_graph()), points, names, slot.code)
    suggestion = SlotSuggestion(
        gate_event_id=gate_event.id if gate_event else None, area_id=area.id, slot_id=slot.id,
        plate_number=gate_event.plate_number if gate_event else None, distance=round(total, 1),
        route=[[round(x, 4), round(y, 4)] for x, y in points], steps=steps, created_at=now or datetime.now(),
    )
    suggestion.slot = slot
    db.add(suggestion)
    return suggestion


def suggestion_dict(s: SlotSuggestion | None) -> dict | None:
    if s is None:
        return None
    return {"id": s.id, "slot": s.slot.code, "row": row_of(s.slot.code), "plate_number": s.plate_number,
            "distance": s.distance, "route": s.route, "steps": s.steps, "gate_event_id": s.gate_event_id,
            "time": s.created_at.isoformat(timespec="seconds"), "slot_status": s.slot.current_status}


def board(db: Session) -> dict:
    """Dữ liệu bảng chỉ dẫn: chỗ trống theo làn (gần cổng trước), ô đang giữ chỗ, gợi ý gần đây."""
    area = guide_area(db)
    if area is None:
        return {"area": None}
    graph = load_graph()
    router = Router(graph)
    slots = db.scalars(select(ParkingSlot).where(ParkingSlot.area_id == area.id,
                                                 ParkingSlot.is_active.is_(True))).all()
    held = held_slot_ids(db, area.id)
    lanes: dict[str, dict] = {}
    for s in slots:
        lane = graph["rows"].get(row_of(s.code))
        name = router.edge_name.get(frozenset(lane), "khác") if lane else "khác"
        info = lanes.setdefault(name, {"name": name, "rows": [], "free": 0, "held": 0, "total": 0, "lane": lane})
        if row_of(s.code) not in info["rows"]:
            info["rows"].append(row_of(s.code))
        info["total"] += 1
        if s.current_status == "free":
            info["free"] += 1
            info["held"] += s.id in held
    result = []
    for info in lanes.values():
        lane = info.pop("lane")
        if lane and all(n in router.cost for n in lane):
            head = min(lane, key=lambda n: router.cost[n])
            nodes = router.path_to(head)
            tail = next(n for n in lane if n != head)
            points = [router.nodes[n] for n in nodes] + [router.nodes[tail]]
            names = [router.edge_name[frozenset(p)] for p in zip(nodes, nodes[1:])] + [info["name"]]
            steps, turns = turns_along(router, points, names)
            info.update(distance=round(router.cost[head], 1), steps=steps, turns=turns,
                        route=[[round(x, 4), round(y, 4)] for x, y in points])
        else:
            info.update(distance=math.inf, steps=[], turns=[], route=[])
        info["available"] = info["free"] - info["held"]
        result.append(info)
    result.sort(key=lambda x: x["distance"])
    for info in result:
        if info["distance"] == math.inf:
            info["distance"] = None

    recent = db.scalars(select(SlotSuggestion).where(SlotSuggestion.area_id == area.id)
                        .order_by(SlotSuggestion.id.desc()).limit(8)).all()
    last_run = db.scalar(select(DetectionRun).prefix_with("STRAIGHT_JOIN", dialect="mysql").join(Camera)
                         .where(Camera.area_id == area.id).order_by(DetectionRun.id.desc()).limit(1))
    nearest = plan(db, area, held)
    upcoming = None
    if nearest:
        total, slot, points, names = nearest[0]
        upcoming = {"slot": slot.code, "distance": round(total, 1), "steps": directions(router, points, names, slot.code),
                    "route": [[round(x, 4), round(y, 4)] for x, y in points]}
    return {
        "area": {"id": area.id, "name": area.name},
        "entrance": {"label": graph.get("entrance_label", "Cổng"), "point": graph["nodes"][graph["entrance"]]},
        "graph": {"nodes": graph["nodes"], "edges": [[a, b] for a, b, _ in graph["edges"]]},
        "frame": graph["frame"],
        "total": len(slots), "free": sum(s.current_status == "free" for s in slots), "held": len(held),
        "available": len(nearest), "next": upcoming,
        "lanes": result,
        "recent": [suggestion_dict(s) for s in recent],
        "camera_image": last_run.result_image if last_run else None,
        "updated_at": last_run.captured_at.isoformat(timespec="seconds") if last_run else None,
        "hold_minutes": GUIDE_HOLD_MINUTES,
    }
