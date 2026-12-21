"""Verdict sur un produit. Règles bloquantes d'abord, ensuite les seuils de marge."""

from __future__ import annotations

from .profit import Fees, Profit

REJECT_RULE = "À rejeter : règle plateforme"
MISSING = "Données manquantes"
REJECT_MARGIN = "À rejeter : marge faible"
TO_STUDY = "À étudier"
TO_TEST = "À tester"

# Ordre d'affichage : les meilleurs verdicts en premier.
VERDICT_ORDER = {TO_TEST: 0, TO_STUDY: 1, MISSING: 2, REJECT_MARGIN: 3, REJECT_RULE: 4}


def decide(
    *,
    supplier_type: str,
    sales_observed: float | None,
    competitors: float | None,
    risk: str,
    profit: Profit | None,
    fees: Fees,
) -> str:
    """Retourne le verdict.

    Ordre des règles :
    1. Fournisseur de type "Retailer" : rejet (acheter chez un détaillant après la vente
       n'est pas autorisé sur eBay ni sur Amazon, d'après leurs règles de dropshipping).
    2. Données manquantes (type de fournisseur inconnu, ventes, concurrents ou prix absents).
    3. Marge nette ET bénéfice net au-dessus des seuils : "À tester" (ou "À étudier" si risque élevé).
    4. Sinon : marge faible.
    """
    if supplier_type == "Retailer":
        return REJECT_RULE

    if supplier_type in ("", "Inconnu") or sales_observed is None or competitors is None or profit is None:
        return MISSING

    if profit.margin >= fees.min_margin and profit.net_profit >= fees.min_net_profit:
        return TO_STUDY if risk == "Élevé" else TO_TEST

    return REJECT_MARGIN
