import csv
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

THRESHOLD = 58
TITLE = "스마트 팩토리 온도 관제판"


def alert_periods(records):
    period = []
    previous = None
    for time, temp in records:
        current = datetime.strptime(time, "%H:%M")
        if period and (temp <= THRESHOLD or current - previous != timedelta(hours=1)):
            yield period
            period = []
        if temp > THRESHOLD:
            period.append((time, temp))
        previous = current
    if period:
        yield period


def write_report(path, records, average_label, peak_label, exceeded):
    cards = [
        ("기록 수", f"{len(records)}건"),
        ("평균 온도", average_label),
        ("최고 온도와 시각", peak_label),
        ("경보 수", f"{exceeded}건"),
    ]
    summary = "\n".join(
        f"<div class='card'><dt>{label}</dt><dd>{escape(value)}</dd></div>"
        for label, value in cards
    )

    # Include zero and the threshold in the chart scale.
    low = min(0, min((temp for _, temp in records), default=0))
    high = max(THRESHOLD, max((temp for _, temp in records), default=0))
    zero = 100 * (-low) / (high - low)
    bars = []
    rows = []
    for time, temp in records:
        time = escape(time)
        alert = temp > THRESHOLD
        status = "경보" if alert else "정상"
        position = 100 * (temp - low) / (high - low)
        left, width = min(zero, position), abs(position - zero)
        bar_class = "bar alert" if alert else "bar"
        bars.append(
            f"<li><span>{time}</span><span class='track' aria-hidden='true'>"
            f"<span class='{bar_class}' style='left:{left:.4f}%;width:{width:.4f}%'>"
            f"</span></span><span>{temp}도"
            f"{' · 경보' if alert else ''}</span></li>"
        )
        rows.append(
            f"<tr><th scope='row'>{time}</th><td>{temp}도</td><td>{status}</td></tr>"
        )

    chart = "".join(bars) or "<li>기록 없음</li>"
    table = "".join(rows) or "<tr><td colspan='3'>기록 없음</td></tr>"
    path.write_text(
        f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title>
<style>
body {{ margin: 0; background: #eef4fb; color: #162942; font: 1rem/1.5 system-ui, sans-serif; }}
main {{ max-width: 60rem; margin: auto; padding: 1.25rem; }}
header {{ background: #143f79; color: white; border-radius: .7rem; padding: 1.25rem; }}
h1, h2, p {{ margin: 0 0 .6rem; }}
section {{ margin-top: 1.25rem; padding: 1rem; background: white; border-radius: .7rem; }}
.summary {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(10rem,1fr)); gap: .75rem; margin: 0; }}
.card {{ padding: .75rem; background: #e8f1ff; border-radius: .5rem; }}
dd {{ margin: .25rem 0 0; font-size: 1.15rem; font-weight: bold; }}
ul {{ list-style: none; padding: 0; margin: 0; }}
li {{ display: grid; grid-template-columns: 3.3rem minmax(2rem,1fr) 7.5rem; gap: .5rem; align-items: center; margin: .4rem 0; }}
.track {{ position: relative; display: block; height: .9rem; background: #e8eef6; border-radius: .2rem; }}
.bar {{ position: absolute; height: 100%; border-radius: .2rem; background: #2164bd; }}
.bar.alert {{ background: #bc263b; }}
table {{ width: 100%; border-collapse: collapse; text-align: left; }}
th, td {{ padding: .45rem .6rem; border-bottom: 1px solid #ccd9e9; }}
thead {{ background: #e8f1ff; }}
</style>
</head>
<body>
<main>
<header><h1>{TITLE}</h1><p>기준값 {THRESHOLD}도 초과 시 경보</p></header>
<section><h2>요약</h2><dl class="summary">{summary}</dl></section>
<section><h2>시간별 온도</h2><p>파란색은 정상, 빨간색은 경보입니다.</p><ul>{chart}</ul></section>
<section><h2>전체 기록</h2><table>
<thead><tr><th scope="col">시간</th><th scope="col">온도</th><th scope="col">상태</th></tr></thead>
<tbody>{table}</tbody>
</table></section>
</main>
</body>
</html>
""",
        encoding="utf-8",
    )


def main():
    log_path = Path(__file__).with_name("sensor_log.csv")
    with log_path.open(newline="", encoding="utf-8-sig") as file:
        records = [(row["시간"], float(row["온도"])) for row in csv.DictReader(file)]

    print(TITLE)
    print("=" * 30)
    print(f"전체 기록 수: {len(records)}건")
    if records:
        average = sum(temp for _, temp in records) / len(records)
        peak_time, peak = max(records, key=lambda record: record[1])
        average_label = f"{average:.1f}도"
        peak_label = f"{peak}도 ({peak_time})"
    else:
        average_label = peak_label = "기록 없음"
    print(f"평균 온도: {average_label}")
    print(f"최고 온도: {peak_label}")

    exceeded = sum(temp > THRESHOLD for _, temp in records)
    print(f"{THRESHOLD}도 초과 기록 수: {exceeded}건")

    records.sort(key=lambda record: record[0])
    for time, temp in records:
        bar = "■" * max(0, int(temp - 45))
        alert = " 경보" if temp > THRESHOLD else ""
        print(f"{time} {temp}도 {bar}{alert}".rstrip())

    print("경보 구간")
    if not exceeded:
        print("없음")
    for period in alert_periods(records):
        span = period[0][0]
        if len(period) > 1:
            span += f"~{period[-1][0]}"
        peak = max(temp for _, temp in period)
        print(f"{span} | {len(period)}건 | 최고 {peak}도")


    write_report(log_path.with_name("report.html"), records, average_label, peak_label, exceeded)


if __name__ == "__main__":
    main()
