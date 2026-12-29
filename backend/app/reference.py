"""Referenzdaten: Länder (ISO-3166 Alpha-2) mit MSCI-Klasse und Namen, GICS-Sektoren mit Aliasen."""
import re

DM, EM, FM = "Industrieländer", "Schwellenländer", "Sonstige"

# (ISO, deutscher Name, englischer Name, MSCI-Klasse). Klassifikation MSCI, Stand 2026.
COUNTRIES = [
    ("US", "USA", "United States", DM), ("CA", "Kanada", "Canada", DM),
    ("AT", "Österreich", "Austria", DM), ("BE", "Belgien", "Belgium", DM),
    ("DK", "Dänemark", "Denmark", DM), ("FI", "Finnland", "Finland", DM),
    ("FR", "Frankreich", "France", DM), ("DE", "Deutschland", "Germany", DM),
    ("IE", "Irland", "Ireland", DM), ("IL", "Israel", "Israel", DM),
    ("IT", "Italien", "Italy", DM), ("NL", "Niederlande", "Netherlands", DM),
    ("NO", "Norwegen", "Norway", DM), ("PT", "Portugal", "Portugal", DM),
    ("ES", "Spanien", "Spain", DM), ("SE", "Schweden", "Sweden", DM),
    ("CH", "Schweiz", "Switzerland", DM), ("GB", "Großbritannien", "United Kingdom", DM),
    ("AU", "Australien", "Australia", DM), ("HK", "Hongkong", "Hong Kong", DM),
    ("JP", "Japan", "Japan", DM), ("NZ", "Neuseeland", "New Zealand", DM),
    ("SG", "Singapur", "Singapore", DM),
    ("BR", "Brasilien", "Brazil", EM), ("CL", "Chile", "Chile", EM),
    ("CO", "Kolumbien", "Colombia", EM), ("MX", "Mexiko", "Mexico", EM),
    ("PE", "Peru", "Peru", EM), ("CZ", "Tschechien", "Czech Republic", EM),
    ("EG", "Ägypten", "Egypt", EM), ("GR", "Griechenland", "Greece", EM),
    ("HU", "Ungarn", "Hungary", EM), ("KW", "Kuwait", "Kuwait", EM),
    ("PL", "Polen", "Poland", EM), ("QA", "Katar", "Qatar", EM),
    ("SA", "Saudi-Arabien", "Saudi Arabia", EM), ("ZA", "Südafrika", "South Africa", EM),
    ("TR", "Türkei", "Turkey", EM), ("AE", "Vereinigte Arabische Emirate", "United Arab Emirates", EM),
    ("CN", "China", "China", EM), ("IN", "Indien", "India", EM),
    ("ID", "Indonesien", "Indonesia", EM), ("KR", "Südkorea", "South Korea", EM),
    ("MY", "Malaysia", "Malaysia", EM), ("PH", "Philippinen", "Philippines", EM),
    ("TW", "Taiwan", "Taiwan", EM), ("TH", "Thailand", "Thailand", EM),
    ("AR", "Argentinien", "Argentina", FM), ("VN", "Vietnam", "Vietnam", FM),
    ("NG", "Nigeria", "Nigeria", FM), ("KE", "Kenia", "Kenya", FM),
    ("MA", "Marokko", "Morocco", FM), ("PK", "Pakistan", "Pakistan", FM),
    ("RO", "Rumänien", "Romania", FM), ("KZ", "Kasachstan", "Kazakhstan", FM),
    ("LU", "Luxemburg", "Luxembourg", FM), ("BM", "Bermuda", "Bermuda", FM),
    ("KY", "Kaimaninseln", "Cayman Islands", FM), ("JE", "Jersey", "Jersey", FM),
    ("MO", "Macau", "Macau", FM), ("UY", "Uruguay", "Uruguay", FM),
    ("IS", "Island", "Iceland", FM), ("BH", "Bahrain", "Bahrain", FM),
    ("RU", "Russland", "Russia", FM),
]

REGION = {iso: cls for iso, _, _, cls in COUNTRIES}
COUNTRY_NAME_DE = {iso: de for iso, de, _, _ in COUNTRIES}

GICS_SECTORS = ["IT", "Gesundheit", "Finanzen", "Zyklischer Konsum", "Basiskonsum", "Industrie",
                "Kommunikation", "Energie", "Grundstoffe", "Versorger", "Immobilien"]
UNKNOWN = "Unbekannt"
CASH_OTHER = "Cash/Sonstiges"
CRYPTO = "Krypto"


def _norm(s: str) -> str:
    return re.sub(r"[^a-zäöüß]", "", s.lower())


_SECTOR_ALIASES = {
    "IT": ["IT", "Information Technology", "Informationstechnologie", "Technology", "Technologie", "Tech"],
    "Gesundheit": ["Gesundheit", "Health Care", "Healthcare", "Gesundheitsversorgung", "Gesundheitswesen", "Medizin"],
    "Finanzen": ["Finanzen", "Financials", "Financial Services", "Finanzwesen", "Finanzdienstleistungen"],
    "Zyklischer Konsum": ["Zyklischer Konsum", "Consumer Discretionary", "Consumer Cyclical",
                          "Zyklische Konsumgüter", "Nicht-Basiskonsumgüter"],
    "Basiskonsum": ["Basiskonsum", "Consumer Staples", "Consumer Defensive", "Basiskonsumgüter", "Nichtzyklische Konsumgüter"],
    "Industrie": ["Industrie", "Industrials", "Industriegüter"],
    "Kommunikation": ["Kommunikation", "Communication", "Communication Services", "Kommunikationsdienste",
                      "Telekommunikation", "Telecommunication Services"],
    "Energie": ["Energie", "Energy"],
    "Grundstoffe": ["Grundstoffe", "Materials", "Basic Materials", "Materialien", "Roh-, Hilfs- & Betriebsstoffe", "Rohstoffe"],
    "Versorger": ["Versorger", "Utilities", "Versorgungsbetriebe"],
    "Immobilien": ["Immobilien", "Real Estate"],
    CASH_OTHER: ["Cash and/or Derivatives", "Cash und/oder Derivate", "Cash", "Derivatives", "Money Market",
                 "Geldmarkt", "Other", "Sonstige", "Sonstiges", "Cash/Sonstiges"],
}
_SECTOR_LOOKUP = {_norm(a): s for s, aliases in _SECTOR_ALIASES.items() for a in aliases}

_COUNTRY_LOOKUP = {}
for _iso, _de, _en, _ in COUNTRIES:
    for _name in (_iso, _de, _en):
        _COUNTRY_LOOKUP[_norm(_name)] = _iso
for _alias, _iso in {
    "Vereinigte Staaten": "US", "Vereinigte Staaten von Amerika": "US", "USA": "US", "United States of America": "US",
    "Vereinigtes Königreich": "GB", "UK": "GB", "Great Britain": "GB",
    "Korea (Südkorea)": "KR", "Korea": "KR", "Korea, Republic of": "KR", "Republic of Korea": "KR",
    "Tschechische Republik": "CZ", "Czechia": "CZ", "Hong Kong SAR": "HK", "Hongkong SAR": "HK",
    "Türkiye": "TR", "Russische Föderation": "RU", "Cayman": "KY", "Cayman Islands": "KY",
}.items():
    _COUNTRY_LOOKUP[_norm(_alias)] = _iso


def map_sector(raw) -> str:
    if not raw:
        return UNKNOWN
    return _SECTOR_LOOKUP.get(_norm(str(raw)), UNKNOWN)


def map_country(raw) -> str:
    """Name (de/en) oder ISO-Code -> ISO-Alpha-2; unbekannt -> 'XX'."""
    if not raw:
        return "XX"
    return _COUNTRY_LOOKUP.get(_norm(str(raw)), "XX")
