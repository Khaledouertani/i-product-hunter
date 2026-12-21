"""Ligne de commande : lit un CSV de produits, calcule bénéfice + verdict, classe et exporte.

Usage :
    python -m product_hunter data/products_example.csv
    python -m product_hunter data/products_example.csv --fees config/fees.json --out reports/report.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from .profit import Fees, Profit, compute_profit
from .verdict import VERDICT_ORDER, decide

REQUIRED_COLUMNS = ["name", "buy_price", "supplier_shipping", "sell_price"]
OPTIONAL_COLUMNS = ["sales_observed", "competitors", "risk", "supplier_type", "supplier_site", "platform", "notes"]


@dataclass
class Result:
    name: str
    buy_price: float | None
    supplier_shipping: float | None
    sell_price: float | None
    profit: Profit | None
    sales_observed: float | None
    competitors: float | None
    risk: str
    supplier_type: str
    supplier_site: str
    platform: str
    verdict: str
    notes: str


def parse_number(value: str | None) -> float | None:
    """Lit un nombre ('9.00', '9,00', '$9'). Retourne None si la cellule est vide."""
    if value is None:
        return None
    cleaned = value.strip().replace("$", "").replace("€", "").replace(" ", "").replace(",", ".")
    if cleaned == "":
        return None
    return float(cleaned)


def analyze_row(row: dict[str, str], fees: Fees) -> Result:
    buy = parse_number(row.get("buy_price"))
    ship = parse_number(row.get("supplier_shipping"))
    sell = parse_number(row.get("sell_price"))

    profit: Profit | None = None
    if buy is not None and ship is not None and sell is not None and sell > 0:
        profit = compute_profit(sell, buy, ship, fees)

    sales = parse_number(row.get("sales_observed"))
    competitors = parse_number(row.get("competitors"))
    risk = (row.get("risk") or "").strip()
    supplier_type = (row.get("supplier_type") or "").strip()

    verdict = decide(
        supplier_type=supplier_type,
        sales_observed=sales,
        competitors=competitors,
        risk=risk,
        profit=profit,
        fees=fees,
    )
    return Result(
        name=(row.get("name") or "").strip(),
        buy_price=buy,
        supplier_shipping=ship,
        sell_price=sell,
        profit=profit,
        sales_observed=sales,
        competitors=competitors,
        risk=risk,
        supplier_type=supplier_type,
        supplier_site=(row.get("supplier_site") or "").strip(),
        platform=(row.get("platform") or "").strip(),
        verdict=verdict,
        notes=(row.get("notes") or "").strip(),
    )


def load_products(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"Colonnes manquantes dans le CSV : {', '.join(missing)}")
        return [row for row in reader if (row.get("name") or "").strip()]


def rank(results: list[Result]) -> list[Result]:
    """Meilleurs verdicts d'abord, puis bénéfice net décroissant."""
    return sorted(
        results,
        key=lambda r: (VERDICT_ORDER[r.verdict], -(r.profit.net_profit if r.profit else float("-inf"))),
    )


def money(value: float | None) -> str:
    return "-" if value is None else f"{value:,.2f}"


def print_table(results: list[Result]) -> None:
    header = f"{'Produit':34} {'Net $':>8} {'Marge':>7}  Verdict"
    print(header)
    print("-" * len(header) + "-" * 20)
    for r in results:
        net = money(r.profit.net_profit) if r.profit else "-"
        margin = f"{r.profit.margin:.1%}" if r.profit else "-"
        print(f"{r.name[:34]:34} {net:>8} {margin:>7}  {r.verdict}")


def write_csv(results: list[Result], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
        "name", "buy_price", "supplier_shipping", "sell_price",
        "platform_fees", "returns_provision", "net_profit", "margin",
        "sales_observed", "competitors", "risk", "supplier_type", "supplier_site", "platform",
        "verdict", "notes",
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        for r in results:
            p = r.profit
            writer.writerow([
                r.name, money_raw(r.buy_price), money_raw(r.supplier_shipping), money_raw(r.sell_price),
                money_raw(p.platform_fees) if p else "", money_raw(p.returns_provision) if p else "",
                money_raw(p.net_profit) if p else "", f"{p.margin:.4f}" if p else "",
                money_raw(r.sales_observed), money_raw(r.competitors), r.risk, r.supplier_type,
                r.supplier_site, r.platform, r.verdict, r.notes,
            ])


def money_raw(value: float | None) -> str:
    return "" if value is None else f"{value:.2f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="product_hunter", description="Analyse de produits : bénéfice net et verdict.")
    parser.add_argument("csv", type=Path, help="Fichier CSV des produits (voir data/products_example.csv)")
    parser.add_argument("--fees", type=Path, default=Path("config/fees.json"), help="Fichier des frais (EXEMPLES par défaut)")
    parser.add_argument("--out", type=Path, default=None, help="Exporter le classement en CSV")
    args = parser.parse_args(argv)

    fees = Fees.from_json(args.fees)
    results = rank([analyze_row(row, fees) for row in load_products(args.csv)])

    print_table(results)
    print("\nRappel : les frais de config/fees.json sont des EXEMPLES. Vérifie-les avant toute décision.")
    if args.out:
        write_csv(results, args.out)
        print(f"Classement exporté : {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
