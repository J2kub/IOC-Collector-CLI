import argparse
from app.db import Base, engine, get_session
from app.models import Source, URLRecord, IPAddress
from app.sources.openphish import iter_openphish_urls
from app.sources.urlhaus import iter_urlhaus_urls
from app.sources.alienvault import iter_alienvault_iocs
from app.utils.classifier import classify_ioc
from sqlalchemy import text, func
def create_tables():
    Base.metadata.create_all(bind=engine)

def get_or_create_source_id(name: str) -> int:
    with get_session() as session:
        source = session.query(Source).filter_by(name=name).first()
        if source is None:
            source = Source(name=name)
            session.add(source)
            session.flush()
        return int(source.id)
    
def ingest_openphish_urls(source_id: int) -> int:
    urls = iter_openphish_urls()
    inserted = 0

    with get_session() as session:
        for value in urls:
            existing = session.query(URLRecord).filter_by(value=value).first()
            if existing:
                continue

            url_record = URLRecord(
                value=value,
                source_id=source_id,
            )
            session.add(url_record)
            inserted += 1

    return inserted

def ingest_urlhaus_urls(source_id: int) -> int:
    urls = iter_urlhaus_urls()
    inserted = 0

    with get_session() as session:
        for value in urls:
            existing = session.query(URLRecord).filter_by(value=value).first()
            if existing:
                continue

            url_record = URLRecord(
                value=value,
                source_id=source_id,
            )
            session.add(url_record)
            inserted += 1

    return inserted

def ingest_alienvault_iocs(source_id: int) -> int:
    values = iter_alienvault_iocs()
    inserted = 0

    with get_session() as session:
        for value in values:
            kind = classify_ioc(value)

            if kind == "ip":
                existing = session.query(IPAddress).filter_by(value=value).first()
                if existing:
                    continue
                record = IPAddress(value=value, source_id=source_id)
                session.add(record)
            else:
                existing = session.query(URLRecord).filter_by(value=value).first()
                if existing:
                    continue
                record = URLRecord(value=value, source_id=source_id)
                session.add(record)

            inserted += 1

    return inserted

def purge_source_data(source_name: str) -> tuple[int, int]:
    with get_session() as session:
        source = session.query(Source).filter_by(name=source_name).first()
        if source is None:
            return 0, 0

        deleted_urls = (
            session.query(URLRecord)
            .filter(URLRecord.source_id == source.id)
            .delete(synchronize_session=False)
        )

        deleted_ips = (
            session.query(IPAddress)
            .filter(IPAddress.source_id == source.id)
            .delete(synchronize_session=False)
        )

    vacuum_analyze()
    return int(deleted_urls), int(deleted_ips)

def purge_all_data() -> tuple[int, int]:
    with get_session() as session:
        deleted_urls = session.query(URLRecord).delete(synchronize_session=False)
        deleted_ips = session.query(IPAddress).delete(synchronize_session=False)

    vacuum_analyze()
    return int(deleted_urls), int(deleted_ips)

def vacuum_analyze() -> None:
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        conn.execute(text("VACUUM ANALYZE"))

def get_stats() -> list[tuple[str, int, int]]:
    results: list[tuple[str, int, int]] = []

    with get_session() as session:
        rows = (
            session.query(
                Source.name.label("name"),
                func.count(func.distinct(URLRecord.id)).label("url_count"),
                func.count(func.distinct(IPAddress.id)).label("ip_count"),
            )
            .outerjoin(URLRecord, URLRecord.source_id == Source.id)
            .outerjoin(IPAddress, IPAddress.source_id == Source.id)
            .group_by(Source.id, Source.name)
            .order_by(Source.name)
            .all()
        )

        for row in rows:
            results.append((row.name, int(row.url_count), int(row.ip_count)))

    return results
def main() -> None:
    parser = argparse.ArgumentParser(
        description= "IOC collector CLI - fetchuje IOSs a uklada do databazy"
    )
    subparsers = parser.add_subparsers(dest="command",required=True)
    
    #init-db: vytvorenie tabuliek
    subparsers.add_parser("init-db", help="Creater database tables.")
    
    #stats: vypise pocty URL/IP podla zdrojov
    subparsers.add_parser(
        "stats",
        help="Show number od URLs and IPs per source."
    )
    #fetch openphish: stiahne a ulozi URLs 
    subparsers.add_parser(
        "fetch-openphish", help="Fetch and store URLs from openphish."
    )
    
    subparsers.add_parser(
        "fetch-urlhaus",
        help="Fetch and store URLs from URLhaus CSV feed"
    )

    subparsers.add_parser(
        "fetch-alienvault",
        help="Fetch and store IOCs from Alienvault feed"
    )

    subparsers.add_parser("purge-openphish", help="Delete all OpenPhish records and vacuum DB.")
    subparsers.add_parser("purge-urlhaus", help="Delete all URLhaus records and vacuum DB.")
    subparsers.add_parser("purge-alienvault", help="Delete all AlienVault records and vacuum DB.")
    subparsers.add_parser("purge-all", help="Delete all IOC data and vacuum DB.")

    args = parser.parse_args()
    
    if args.command == "init-db":
        create_tables()
        print("Tables created cuccessfully.")
        return
    
    if args.command == "stats":
        create_tables() # pre istotu
        stats = get_stats()
        if not stats:
            print("No data in database yet.")
            return
        
        print("Stats per source")
        for name , url_count, ip_count in stats:
            print(f"- {name}: {url_count} URL(s), {ip_count} IP address(es)")
        return

    if args.command == "fetch-openphish":
        create_tables()
        source_id = get_or_create_source_id("OpenPhish")

        inserted_count = ingest_openphish_urls(source_id)
        print(f"Inserted {inserted_count} new URLs from OpenPhish feed.")
        return

    if args.command == "fetch-urlhaus":
        create_tables()
        source_id = get_or_create_source_id("URLhaus")

        inserted_count = ingest_urlhaus_urls(source_id)
        print(f"Inserted {inserted_count} new URLs from URLhaus feed.")
        return

    if args.command == "fetch-alienvault":
        create_tables()
        source_id = get_or_create_source_id("Alienvault")

        inserted_count = ingest_alienvault_iocs(source_id)
        print(f"Inserted {inserted_count} new IOCs from Alienvault feed")
        return

    if args.command == "purge-openphish":
        create_tables()
        deleted_urls, deleted_ips = purge_source_data("OpenPhish")
        print(f"Purged OpenPhish: {deleted_urls} URL(s), {deleted_ips} IP address(es) deleted.")
        return

    if args.command == "purge-urlhaus":
        create_tables()
        deleted_urls, deleted_ips = purge_source_data("URLhaus")
        print(f"Purged URLhaus: {deleted_urls} URL(s), {deleted_ips} IP address(es) deleted.")
        return

    if args.command == "purge-alienvault":
        create_tables()
        deleted_urls, deleted_ips = purge_source_data("Alienvault")
        print(f"Purged AlienVault: {deleted_urls} URL(s), {deleted_ips} IP address(es) deleted.")
        return

    if args.command == "purge-all":
        create_tables()
        deleted_urls, deleted_ips = purge_all_data()
        print(f"Purged all IOC data: {deleted_urls} URL(s), {deleted_ips} IP address(es) deleted.")
        return


if __name__ == "__main__":
    main()