"""Bilingual educational descriptions for the fictional market catalog."""

from __future__ import annotations

from .Localization import missing_content_marker, normalize_language


ASSET_ENGLISH = {
    "SIMTECH": ("Equity fund", "Technology", "A fictional high-growth, high-volatility technology equity fund."),
    "SIMVALUE": ("Equity fund", "Diversified sectors", "A fictional value equity fund diversified across several sectors."),
    "SIMGREEN": ("Stock", "Clean energy", "Develops solar farms and energy storage systems and sells clean electricity."),
    "SIMBOND": ("Bond fund", "High-quality bonds", "A fictional bond fund with lower volatility than equities."),
    "SIMGOLD": ("Commodity fund", "Gold", "A fictional gold fund for learning about alternative assets."),
    "SIMREIT": ("Property fund", "Buildings and warehouses", "A fictional property-income fund with both income and price volatility."),
    "SIMNOVA": ("Stock", "Cloud software", "Develops cloud accounting and management software for small businesses."),
    "SIMFOOD": ("Stock", "Food and beverages", "Produces ready meals, beverages, and alternative-protein products."),
    "SIMMED": ("Stock", "Medical devices", "Makes diagnostic equipment, patient monitors, and digital clinic systems."),
    "SIMAUTO": ("Stock", "Electric vehicles", "Makes electric buses, batteries, and public-transport charging systems."),
    "SIMTEL": ("Stock", "Telecommunications", "Provides fibre networks, data centres, and enterprise connectivity."),
    "SIMLOGI": ("Stock", "Logistics", "Provides warehouses, cold storage, and last-mile parcel delivery."),
    "SIMAI": ("Stock", "Artificial intelligence", "Builds analytics, AI assistants, and business automation systems."),
    "SIMRETL": ("Stock", "Retail", "Operates shops and an online platform with branch pickup services."),
    "SIMMAT": ("Stock", "Construction materials", "Produces lower-carbon cement, insulation, and recycled building materials."),
    "SIMAERO": ("Stock", "Aerospace", "Makes survey drones, aircraft parts, and flight-control systems."),
    "SIMFIN": ("Stock", "Financial services", "Provides digital payments, small-business lending, and fraud detection."),
    "SIMBIO": ("Stock", "Biotechnology", "Researches laboratory tests, drought-resistant seeds, and biological products."),
    "SIMWATR": ("Stock", "Water utilities", "Designs water filtration and wastewater systems and manages water networks."),
    "SIMCYBR": ("Stock", "Cybersecurity", "Provides cyber monitoring, data protection, and incident response."),
    "SIMGAME": ("Stock", "Games and digital media", "Develops mobile games, streaming media, and digital intellectual property."),
}


def asset_content(asset, language: str) -> dict[str, str]:
    """Return one language only; never borrow a missing description."""
    language = normalize_language(language)
    if language == "thai":
        return {
            "name": str(asset.name),
            "asset_class": str(asset.asset_class),
            "sector": str(asset.sector),
            "description": str(asset.description),
        }
    values = ASSET_ENGLISH.get(str(asset.symbol).upper())
    if not values:
        marker = missing_content_marker(f"asset.{asset.symbol}", language)
        return {"name": marker, "asset_class": marker, "sector": marker, "description": marker}
    asset_class, sector, description = values
    return {
        "name": str(asset.name),
        "asset_class": asset_class,
        "sector": sector,
        "description": description,
    }
