from collections import defaultdict, deque
from datetime import datetime

from lib.runevent import column_lineage_facet, dataset, to_wire
from lib.types import ColumnEdge, ColumnRef, DatasetRef, ImpactResult, RunContext


def reachable(origin: ColumnRef, edges: set[ColumnEdge]) -> dict[ColumnRef, list[ColumnRef]]:
    """Cấp sẵn: duyệt theo chiều rộng, trả {cột tới được: đường đi từ origin}, kể cả origin."""
    neighbors = defaultdict(list)
    for edge in sorted(edges):
        neighbors[edge.source].append(edge.target)
    visited = {origin: [origin]}
    queue = deque([origin])
    while queue:
        node = queue.popleft()
        for child in neighbors[node]:
            if child not in visited:
                visited[child] = visited[node] + [child]
                queue.append(child)
    return visited


def build_run_event(context: RunContext, event_type: str, inputs: list[DatasetRef],
                    outputs: list[DatasetRef], column_edges: list[ColumnEdge]) -> dict:
    """Nhận ngữ cảnh run, loại sự kiện, danh sách dataset vào, ra và cạnh cấp cột.
    Trả đối tượng RunEvent hợp lệ theo schema OpenLineage kèm facet thích hợp.
    FAIL và START không công bố output thành công. Dataset thiếu version bỏ qua facet version.
    Một job thành công có 2 sự kiện chung runId, START và COMPLETE, với input có thể mang delta:14.
    Helper: dataset(ref) hoặc dataset(ref, column_lineage_facet(ref, column_edges)) và
    to_wire(context, event_type, inputs, outputs). dataset tự thêm facet version khi ref.version có giá trị.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58, Ch7 s75–s77 và s96.
    """
    if event_type not in {"START", "COMPLETE", "FAIL"}:
        raise ValueError("Loại sự kiện lineage chưa được hỗ trợ")
    sources = [dataset(ref) for ref in sorted(inputs)]
    published = []
    if event_type == "COMPLETE":
        published = [dataset(ref, column_lineage_facet(ref, column_edges)) for ref in sorted(outputs)]
    return to_wire(context, event_type, sources, published)


def _output_edges(event: dict):
    for output in event.get("outputs", []):
        lineage = output.get("facets", {}).get("columnLineage", {})
        for field, details in lineage.get("fields", {}).items():
            target = ColumnRef(output["namespace"], output["name"], field)
            for item in details.get("inputFields", []):
                source = ColumnRef(item["namespace"], item["name"], item["field"])
                yield ColumnEdge(source, target)


def trace_impact(events: list[dict], origin: ColumnRef, run_ids: set[str],
                 expected_edges: set[ColumnEdge]) -> ImpactResult:
    """Nhận RunEvent, cột gốc, tập runId của lô và tập cạnh kỳ vọng.
    Trả ImpactResult(coverage, observed_edges, impacts, paths):
    coverage là chuỗi "n/m"; observed_edges là danh sách ColumnEdge không trùng, đã sắp xếp;
    impacts là {"serving.orders_agent/order_status": "CONFIRMED_IMPACT" hoặc "POSSIBLE_IMPACT"},
    khóa dạng "<dataset>/<field>", không gồm origin; paths cùng khóa, giá trị là list[ColumnRef].
    Hàm reachable ở trên đã cấp phần duyệt đồ thị.
    Bỏ run thiếu terminal thành công. Đồ thị có thể lặp cạnh hoặc có chu trình.
    Quan sát 2 trong 3 cạnh kỳ vọng cho độ phủ 2/3. Đường phụ thuộc cạnh thiếu chỉ có thể là POSSIBLE_IMPACT.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch5 s45–s58, Ch7 s75–s77 và s96.
    """
    runs = defaultdict(list)
    for event in events:
        run_id = event["run"]["runId"]
        if run_id in run_ids:
            runs[run_id].append(event)

    observed = set()
    for run in runs.values():
        if len(run) != 2:
            continue
        start, end = sorted(run, key=lambda event: datetime.fromisoformat(event["eventTime"]))
        if start["eventType"] != "START" or end["eventType"] != "COMPLETE":
            continue
        if any(start["job"][key] != end["job"][key] for key in ("namespace", "name")):
            continue
        observed.update(_output_edges(end))

    confirmed = reachable(origin, observed)
    possible = reachable(origin, observed | expected_edges)
    impacts, paths = {}, {}
    for column, path in possible.items():
        if column == origin:
            continue
        key = f"{column.name}/{column.field}"
        impacts[key] = "CONFIRMED_IMPACT" if column in confirmed else "POSSIBLE_IMPACT"
        paths[key] = confirmed.get(column, path)
    coverage = f"{len(observed & expected_edges)}/{len(expected_edges)}"
    return ImpactResult(coverage, sorted(observed), impacts, paths)
