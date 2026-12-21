"""Calcul du bénéfice net. Code déterministe : aucune IA ici, seulement des maths testées."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Fees:
    """Frais et seuils. Les valeurs par défaut du fichier config/fees.json sont des EXEMPLES."""

    commission_pct: float
    payment_pct: float
    fixed_fee: float
    returns_provision_pct: float
    min_margin: float
    min_net_profit: float

    @classmethod
    def from_json(cls, path: str | Path) -> "Fees":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            commission_pct=float(data["commission_pct"]),
            payment_pct=float(data["payment_pct"]),
            fixed_fee=float(data["fixed_fee"]),
            returns_provision_pct=float(data["returns_provision_pct"]),
            min_margin=float(data["min_margin"]),
            min_net_profit=float(data["min_net_profit"]),
        )


@dataclass(frozen=True)
class Profit:
    platform_fees: float
    returns_provision: float
    net_profit: float
    margin: float


def compute_profit(sell_price: float, buy_price: float, supplier_shipping: float, fees: Fees) -> Profit:
    """Bénéfice net = prix de vente - achat - livraison fournisseur - frais plateforme/paiement - provision retours.

    margin = bénéfice net / prix de vente.
    """
    if sell_price <= 0:
        raise ValueError("Le prix de vente doit être supérieur à 0.")
    if buy_price < 0 or supplier_shipping < 0:
        raise ValueError("Le prix d'achat et la livraison ne peuvent pas être négatifs.")

    platform_fees = sell_price * (fees.commission_pct + fees.payment_pct) + fees.fixed_fee
    returns_provision = sell_price * fees.returns_provision_pct
    net_profit = sell_price - buy_price - supplier_shipping - platform_fees - returns_provision
    return Profit(
        platform_fees=platform_fees,
        returns_provision=returns_provision,
        net_profit=net_profit,
        margin=net_profit / sell_price,
    )
