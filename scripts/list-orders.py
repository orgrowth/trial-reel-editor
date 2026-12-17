"""Print a table of shot orders. Pass the items in the order you filmed them."""
import csv
import sys


def orders(items):
    n = len(items)
    if n < 2 or len(set(items)) != n:
        raise ValueError("Supply at least two distinct item names")
    offsets = [0] + [(i + 1) // 2 if i % 2 else -(i // 2) for i in range(1, n)]
    for start in range(n):
        yield [items[(start + offset) % n] for offset in offsets]


if __name__ == "__main__":
    items = sys.argv[1:]
    if len(items) < 2 or len(set(items)) != len(items):
        sys.exit('Usage: python3 list-orders.py "Item A" "Item B" "Item C" ... (unique labels)')
    writer = csv.writer(sys.stdout)
    writer.writerow(["Version"] + ["Shot " + str(i + 1) for i in range(len(items))] + ["End"])
    for v, row in enumerate(orders(items), 1):
        writer.writerow([f"V{v}", *row, "CTA"])
