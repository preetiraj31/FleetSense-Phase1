import duckdb

conn = duckdb.connect("data/warehouse/fleetsense.duckdb", read_only=True)

print(conn.sql("""
    SELECT LocationID, Borough, Zone
    FROM dim_location
    WHERE Zone ILIKE '%airport%'
"""))