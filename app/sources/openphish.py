import logging
from typing import Iterable, List

import requests

OPENPHISH_URL = "https://openphish.com/feed.txt"

logger = logging.getLogger(__name__)

def fetch_openphish_feed()-> str:
    """
    Stiahne textovy feed z Openphish
    
    :return
    raw text - kazdy riadok jedna url.
    """
    response = requests.get(OPENPHISH_URL, timeout=15)
    response.raise_for_status()
    logger.info("OpenPhish feed downloaded, lenght=%d bytes", len(response.text))
    return response.text

def parse_openphish_feed(raw_text:str) -> List[str]:
    """
    rozparsuje na zoznam url retazcov
    preskoci prazdne riadky
    a oreze whitespace.
    """
    urls: List[str] = []
    
    for line in raw_text.splitlines():
        line = line.strip()
        if not line:
            continue
        urls.append(line)
        
    logger.info("Parsed %d URLs from OpenPhish feed", len(urls))
    return urls

def iter_openphish_urls() -> Iterable[str]:
    """
    stiahne feed a vrati iterovane URL
    :return: 
    """
    raw = fetch_openphish_feed()
    return parse_openphish_feed(raw)