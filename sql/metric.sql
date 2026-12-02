CREATE TABLE fact_hourly_zone_demand AS
SELECT
    DATE(tpep_pickup_datetime) AS trip_date,
    EXTRACT(HOUR FROM tpep_pickup_datetime) AS hour,
    PULocationID,
    COUNT(*) AS trip_count,
    SUM(total_amount) AS revenue,
    AVG(fare_amount) AS avg_fare
FROM fact_trips
GROUP BY 1,2,3;