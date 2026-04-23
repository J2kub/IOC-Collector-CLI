import ipaddress
from urllib.parse import urlparse
import logging
def is_ip_address(value: str) -> bool:
    """
    Vracia true ak je hodnota IP adresa IPV4 alebo IPV6
    value:
    1.2.3.4. -> True
    2001:0db8:85a3:0000:000.... -> True
    http://1.2.3.4 -> False
    """
    value = value.strip()
    #ak je to url nechceme to brat
    parsed = urlparse(value)
    if parsed.scheme:
        return False
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False

def classify_ioc(value: str) -> str:
    """
    rozhodne ci IOC patri do url alebo ip
    - ak je to cista UP -> ip
    - inak -> url
    """
    if is_ip_address(value):
        return "ip"
    return "url"