import csv
from datetime import datetime, timedelta
from pathlib import Path

THRESHOLD = 58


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


def main():
    log_path = Path(__file__).with_name("sensor_log.csv")
    with log_path.open(newline="", encoding="utf-8-sig") as file:
        records = [(row["시간"], float(row["온도"])) for row in csv.DictReader(file)]

    print("스마트 팩토리 온도 관제판")
    print("=" * 30)
    print(f"전체 기록 수: {len(records)}건")
    if records:
        average = sum(temp for _, temp in records) / len(records)
        peak_time, peak = max(records, key=lambda record: record[1])
        print(f"평균 온도: {average:.1f}도")
        print(f"최고 온도: {peak}도 ({peak_time})")
    else:
        print("평균 온도: 기록 없음")
        print("최고 온도: 기록 없음")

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


if __name__ == "__main__":
    main()
