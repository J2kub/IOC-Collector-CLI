import csv
import logging
from io import StringIO
from typing import Iterable,List

import requests

URLHAUS_URL = "https://urlhaus.abuse.ch/downloads/csv_recent/"

logger = logging.getLogger(__name__)

def fetch_urlhaus_feed() -> str:
    """
    Stiahne CSV z urlhaus
    -obsahuje to aj komentare a potom hlavicku s datami
    """
    response = requests.get(URLHAUS_URL,timeout=30)
    response.raise_for_status()
    logger.info("URLhaus feed downloaded, lenght=%d bytes",len(response.text))
    return response.text

def parse_urlhaus_feed(raw_text: str) -> List[str]:
    """
    rozparsuje CSV a vrati zoznam URLs
    -preskoci komentare zacinajuce '#'
    -pouzije csv.reader na zvysok
    """
    #odfiltrujeme komentare
    lines: List[str] = []
    for line in raw_text.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        lines.append(line)
        
    if not lines:
        logger.warning("URLhaus feed has no data.")
        return []
    
    #csv ako file-like objekt
    csv_buffer = StringIO("\n".join(lines))
    reader = csv.reader(csv_buffer)
    urls: List[str] = []
    
    for row in reader:
        if len(row) <3:
            continue
        url_value = row[2].strip()
        if not url_value:
            continue
        urls.append(url_value)
        
    logger.info("Parsed %d URLs from URLhaus feed", len(urls))
    return urls

def iter_urlhaus_urls() -> Iterable[str]:
    """
    Convinience funkcia: stiahne feed a vrati iterovatelne URL.
    """
    raw = fetch_urlhaus_feed()
    return parse_urlhaus_feed(raw)