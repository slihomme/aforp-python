"""Inventaire du parc : structures de données (lab 1.2), CSV (lab 2.2) et YAML (lab 2.3)."""
import csv
import logging
from pathlib import Path

import yaml

log = logging.getLogger(__name__)

REQUIRED_KEYS = {"name", "host", "role", "ports"}


class InventoryError(Exception):
    """Inventaire absent ou mal formé."""


# ---------- Lab 1.2 : listes et dictionnaires ----------
def count_by_role(servers: list[dict]) -> dict[str, int]:
    """Compte les serveurs par rôle."""
    counts: dict[str, int] = {}
    for server in servers:
        counts[server["role"]] = counts.get(server["role"], 0) + 1
    return counts


def down_servers(servers: list[dict]) -> list[str]:
    """Renvoie les noms des serveurs arrêtés."""
    return [s["name"] for s in servers if not s["up"]]


def overloaded(servers: list[dict], threshold: int = 90) -> list[dict]:
    """Renvoie les serveurs dont le CPU dépasse strictement le seuil."""
    return [s for s in servers if s["cpu"] > threshold]


# ---------- Lab 2.2 : CSV ----------
def read_servers_csv(path: str | Path) -> list[dict]:
    """Lit un CSV de serveurs ; les lignes invalides sont ignorées et journalisées."""
    servers = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            lineno = reader.line_num  # numéro réel dans le fichier, lignes vides comprises
            try:
                servers.append({
                    "name": row["name"], "ip": row["ip"], "role": row["role"], "os": row["os"],
                    "cpu": int(row["cpu"]), "ram_gb": int(row["ram_gb"]),
                    "up": row["up"].strip().lower() == "true",
                })
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                log.warning("Ligne %d ignorée : %r (%s)", lineno, row, exc)
    return servers


def stats_by_role(servers: list[dict]) -> dict[str, dict]:
    """Nombre, CPU moyen et RAM totale par rôle."""
    stats: dict[str, dict] = {}
    for s in servers:
        st = stats.setdefault(s["role"], {"count": 0, "cpu_total": 0, "ram_gb": 0})
        st["count"] += 1
        st["cpu_total"] += s["cpu"]
        st["ram_gb"] += s["ram_gb"]
    return {role: {"count": st["count"], "cpu_avg": round(st["cpu_total"] / st["count"], 1),
                   "ram_gb": st["ram_gb"]} for role, st in sorted(stats.items())}


# ---------- Lab 2.3 : YAML ----------
def load_inventory(path: str | Path) -> dict:
    """Charge et valide l'inventaire YAML. Lève InventoryError si le fichier est invalide."""
    try:
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except FileNotFoundError as exc:
        raise InventoryError(f"Inventaire introuvable : {path}") from exc
    except yaml.YAMLError as exc:
        raise InventoryError(f"YAML invalide : {exc}") from exc
    if not isinstance(data, dict) or "environments" not in data:
        raise InventoryError("Clé 'environments' absente")
    for env, content in data["environments"].items():
        for i, server in enumerate(content.get("servers", [])):
            missing = REQUIRED_KEYS - server.keys()
            if missing:
                raise InventoryError(f"{env}, serveur n°{i + 1} : champs manquants {sorted(missing)}")
    return data


def servers_of(inventory: dict, env: str | None = None) -> list[dict]:
    """Liste à plat des serveurs, éventuellement filtrée par environnement."""
    envs = inventory["environments"]
    if env is not None and env not in envs:
        raise InventoryError(f"Environnement inconnu : {env} (disponibles : {', '.join(envs)})")
    selected = [env] if env else list(envs)
    return [{**s, "env": e} for e in selected for s in envs[e].get("servers", [])]
