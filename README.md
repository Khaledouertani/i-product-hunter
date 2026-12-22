# AI Product Hunter

Outil **personnel** pour analyser des produits avant de les vendre en ligne : il calcule le **bénéfice net** après les frais, donne un **verdict** et **classe** les produits.

> **État : version 0.1, point de départ.** Ce n'est pas encore un « agent IA » qui cherche seul des produits. C'est la base de calcul fiable sur laquelle on construit l'agent.

## Pourquoi ce projet existe

L'idée de départ : trouver des produits qui se vendent bien dans de grands marchés (USA, UK, Allemagne) et vérifier s'ils manquent dans de petits marchés (Belgique, Luxembourg, Québec...). Avant de chercher les produits, il faut un moyen **fiable** de dire si un produit rapporte vraiment de l'argent. C'est ce que fait cette version.

Principe : un écart entre deux prix **ne prouve pas** qu'un produit est rentable. Il faut déduire tous les frais et vérifier les règles de la plateforme.

## Ce qui a été fait

1. **Calcul du bénéfice net** (`src/product_hunter/profit.py`). Code classique, testé, sans IA :

   ```
   frais plateforme   = prix de vente × (commission + frais de paiement) + frais fixe
   provision retours  = prix de vente × % de retours
   bénéfice net       = prix de vente − prix d'achat − livraison fournisseur
                        − frais plateforme − provision retours
   marge nette        = bénéfice net / prix de vente
   ```

2. **Verdict automatique** (`src/product_hunter/verdict.py`), dans cet ordre :

   | Ordre | Condition | Verdict |
   |---|---|---|
   | 1 | Fournisseur de type `Retailer` | À rejeter : règle plateforme |
   | 2 | Il manque une donnée (fournisseur ou risque inconnu, ventes, concurrents, prix) | Données manquantes |
   | 3 | Marge ≥ seuil **et** bénéfice net ≥ seuil, risque faible ou moyen | À tester |
   | 3 | Idem mais risque élevé | À étudier |
   | 4 | Sinon | À rejeter : marge faible |

   Pourquoi rejeter les `Retailer` : sur eBay, le dropshipping est accepté seulement avec un **grossiste ou un fabricant**. Acheter chez un détaillant (Amazon, Walmart, AliExpress...) après la vente est interdit et peut faire suspendre le compte. Vérifie toujours les règles officielles de ta plateforme : elles changent.

3. **Programme en ligne de commande** (`src/product_hunter/analyze.py`) : lit un fichier CSV, calcule, classe et exporte le résultat.

4. **Tests automatiques** (`tests/test_profit.py`) : 15 tests. Ils vérifient entre autres l'exemple 30 $ de vente → **12,00 $ de bénéfice net, 40 % de marge** (identique à la fiche tableur d'analyse).

## Structure du projet

```
ai-product-hunter/
├── README.md
├── pyproject.toml
├── config/
│   └── fees.json              # frais et seuils (EXEMPLES, à remplacer)
├── data/
│   └── products_example.csv   # 5 produits FICTIFS pour essayer
├── src/product_hunter/
│   ├── profit.py              # calcul du bénéfice net
│   ├── verdict.py             # règles de décision
│   └── analyze.py             # programme principal (CSV → classement)
├── tests/
│   └── test_profit.py
└── reports/                   # les exports CSV sont créés ici (ignorés par git)
```

## Lancer le projet

Il faut Python 3.10 ou plus. Aucune bibliothèque à installer pour utiliser l'outil.

```bash
git clone <url-du-repo>
cd ai-product-hunter

# Analyser les produits d'exemple
PYTHONPATH=src python3 -m product_hunter data/products_example.csv

# Exporter le classement dans un fichier CSV
PYTHONPATH=src python3 -m product_hunter data/products_example.csv --out reports/report.csv

# Lancer les tests
pip install pytest
python3 -m pytest
```

Résultat sur les produits d'exemple :

```
Produit                               Net $   Marge  Verdict
EXEMPLE FICTIF : accessoire pour a    12.00   40.0%  À tester
EXEMPLE FICTIF : lampe LED            20.15   44.8%  À étudier
EXEMPLE FICTIF : produit sans donn    12.95   51.8%  Données manquantes
EXEMPLE FICTIF : gadget de cuisine     2.54   18.1%  À rejeter : marge faible
EXEMPLE FICTIF : produit acheté ch    18.05   51.6%  À rejeter : règle plateforme
```

## Utiliser tes propres produits

Copie `data/products_example.csv` et remplace les lignes. Colonnes :

| Colonne | Obligatoire | Sens |
|---|---|---|
| `name` | oui | nom du produit |
| `buy_price` | oui | prix chez le fournisseur ($) |
| `supplier_shipping` | oui | livraison fournisseur ($) |
| `sell_price` | oui | prix de vente réel sur la plateforme ($) |
| `sales_observed` | non* | nombre de ventes observées (vraies ventes, pas des annonces) |
| `competitors` | non* | nombre de vendeurs du même produit |
| `risk` | non* | `Faible`, `Moyen` ou `Élevé` |
| `supplier_type` | non* | `Grossiste`, `Retailer` ou `Inconnu` |
| `supplier_site`, `platform`, `notes` | non | informations libres |

\* Si une donnée marquée « non » manque, le verdict est « Données manquantes ». Ce n'est pas une erreur : l'outil refuse de décider sans preuves.

## À modifier avant toute décision

`config/fees.json` contient des **valeurs d'exemple** (commission 13 %, paiement 3 %, frais fixe 0,30 $, retours 3 %). Ce ne sont pas les vrais frais d'une plateforme. Remplace-les par les chiffres officiels de ta plateforme et de ton moyen de paiement. Tu peux aussi changer tes seuils (`min_margin`, `min_net_profit`).

## Ce que cette version ne fait PAS

- Elle **ne cherche pas** de produits toute seule.
- Elle **ne vérifie pas** que deux annonces sont le même produit.
- Elle **ne récupère aucune donnée** sur internet (ventes, prix, concurrents) : tu les saisis dans le CSV.
- Elle **n'achète rien et ne publie rien**. Toute décision reste la tienne.
- Elle ne garantit **aucun gain**. Les calculs sont des estimations.

## Prochaines étapes

1. Choisir **une niche** et remplir 20 produits réels dans le CSV pour voir s'il existe de vraies opportunités.
2. Décider d'une **source de données** autorisée (API officielle ou outil avec licence). Ne pas contourner les protections des sites.
3. Ajouter la **comparaison de produits identiques** (marque, modèle, variante).
4. Ajouter la partie **IA** : résumer et expliquer les résultats. Les calculs restent dans le code testé.
5. Seulement ensuite : alertes, suivi des prix, brouillons d'annonces avec validation humaine.

## Avertissement

Ce projet est un outil d'aide à la décision, pas un conseil financier. Vérifie les règles et les frais de chaque plateforme, ainsi que les obligations légales et fiscales de ton pays, avant de vendre.
