import logging
from typing import Iterable, List
import requests

ALIENVAULT_URL = "https://reputation.alienvault.com/reputation.data"

logger = logging.getLogger(__name__)

def fetch_alienvault_feed() -> str:
    """
    stiahne text feed z Alienvault
    format
    ioc reputation timestamp ...
    :return:
    """
    response = requests.get(ALIENVAULT_URL,timeout=30)
    response.raise_for_status()
    logger.info("Alienvault feed downloaded, lenght=%d bytes",len(response.text))
    return response.text

def parse_alienvault_feed(raw_text: str) -> List[str]:
    """
    Rozparsuje feed a vráti zoznam IOCs.

    - preskočí prázdne riadky a komentáre
    - z každého riadku vezme prvý token
    - z tokenu odreže všetko za prvým '#'
    """
    iocs: List[str] = []

    for line in raw_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        parts = line.split()
        if not parts:
            continue

        # pôvodný prvý token, napr. '49.143.32.6#4#2#Malicious'
        raw_value = parts[0].strip()
        if not raw_value:
            continue

        # IP je časť pred prvým '#'
        value = raw_value.split("#", 1)[0].strip()
        if not value:
            continue

        iocs.append(value)

    logger.info("Parsed %d IOCs from Alienvault feed", len(iocs))
    return iocs

def iter_alienvault_iocs() -> Iterable[str]:
    """
    stiahne feed a vrati iterovane IOCs
    """
    raw = fetch_alienvault_feed()
    return parse_alienvault_feed(raw)